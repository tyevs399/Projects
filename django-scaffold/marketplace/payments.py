from datetime import timedelta
from decimal import Decimal

import stripe
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Order, OrderItem, Product, StripeWebhookEvent


RESERVATION_MINUTES = 30


def stripe_is_configured():
    return bool(settings.STRIPE_SECRET_KEY and settings.STRIPE_WEBHOOK_SECRET)


def stripe_configuration_is_partial():
    return bool(settings.STRIPE_SECRET_KEY) != bool(settings.STRIPE_WEBHOOK_SECRET)


def stripe_client():
    if not settings.STRIPE_SECRET_KEY:
        raise RuntimeError('STRIPE_SECRET_KEY is not configured.')
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def reservation_expiry():
    return timezone.now() + timedelta(minutes=RESERVATION_MINUTES)


def create_checkout_session(request, order, items):
    if settings.STRIPE_CURRENCY != 'usd':
        raise ValueError('This prototype currently supports USD checkout only.')
    client = stripe_client()
    line_items = []
    for item in items:
        cents = int((item['product'].price * Decimal('100')).quantize(Decimal('1')))
        line_items.append({
            'quantity': item['quantity'],
            'price_data': {
                'currency': 'usd',
                'unit_amount': cents,
                'product_data': {'name': item['product'].name},
            },
        })
    expires_at = int(order.reservation_expires_at.timestamp())
    success_url = request.build_absolute_uri(
        f'/orders/{order.confirmation_code}/?session_id={{CHECKOUT_SESSION_ID}}'
    )
    cancel_url = request.build_absolute_uri(f'/checkout/cancel/{order.confirmation_code}/')
    return client.v1.checkout.sessions.create({
        'mode': 'payment',
        'payment_method_types': ['card'],
        'customer_email': order.email,
        'client_reference_id': str(order.confirmation_code),
        'metadata': {'order_code': str(order.confirmation_code)},
        'line_items': line_items,
        'success_url': success_url,
        'cancel_url': cancel_url,
        'expires_at': expires_at,
    })


def mark_order_paid(order_code, session_id):
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(confirmation_code=order_code).first()
        if not order or order.payment_status == Order.PaymentStatus.PAID:
            return order
        if order.payment_status != Order.PaymentStatus.PENDING:
            return order
        if order.stripe_session_id and order.stripe_session_id != session_id:
            return order
        order.stripe_session_id = session_id
        order.payment_status = Order.PaymentStatus.PAID
        order.status = Order.Status.PLACED
        order.save(update_fields=['stripe_session_id', 'payment_status', 'status'])
        return order


def release_order_stock(order_id):
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(pk=order_id).first()
        if not order or order.stock_released or order.payment_status != Order.PaymentStatus.PENDING:
            return False
        order_items = list(OrderItem.objects.filter(order=order).order_by('product_id'))
        products = {
            product.pk: product
            for product in Product.objects.select_for_update().filter(
                pk__in=[item.product_id for item in order_items]
            ).order_by('pk')
        }
        for item in order_items:
            product = products.get(item.product_id)
            if product:
                product.stock += item.quantity
                product.save(update_fields=['stock'])
        order.stock_released = True
        order.payment_status = Order.PaymentStatus.FAILED
        order.status = Order.Status.CANCELLED
        order.save(update_fields=['stock_released', 'payment_status', 'status'])
        return True


def apply_checkout_session_event(event_type, session):
    session_id = session.get('id')
    metadata = session.get('metadata') or {}
    order_code = metadata.get('order_code') or session.get('client_reference_id')
    if not session_id or not order_code:
        return
    order = Order.objects.filter(
        confirmation_code=order_code,
    ).filter(
        stripe_session_id__isnull=True,
    ).first()
    if not order:
        order = Order.objects.filter(
            confirmation_code=order_code,
            stripe_session_id=session_id,
        ).first()
    if not order:
        return
    if event_type in ('checkout.session.completed', 'checkout.session.async_payment_succeeded'):
        if session.get('payment_status') == 'paid':
            mark_order_paid(order.confirmation_code, session_id)
    elif event_type == 'checkout.session.expired':
        release_order_stock(order.pk)


def record_webhook_event(event):
    event_id = event.get('id')
    event_type = event.get('type', '')
    if not event_id:
        return False
    with transaction.atomic():
        record, created = StripeWebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={'event_type': event_type},
        )
        if not created:
            return False
        if event_type.startswith('checkout.session.'):
            apply_checkout_session_event(event_type, event['data']['object'])
        record.processed = True
        record.save(update_fields=['processed'])
    return True


def reconcile_expired_reservations():
    if not stripe_is_configured():
        raise RuntimeError('Both Stripe secret and webhook keys are required for reconciliation.')
    client = stripe_client()
    expired_orders = Order.objects.filter(
        payment_status=Order.PaymentStatus.PENDING,
        reservation_expires_at__lte=timezone.now(),
    ).exclude(stripe_session_id__isnull=True)
    reconciled = 0
    for order in expired_orders.iterator():
        try:
            session = client.v1.checkout.sessions.retrieve(order.stripe_session_id)
            if session.status == 'open':
                session = client.v1.checkout.sessions.expire(order.stripe_session_id)
            if session.status == 'expired':
                reconciled += release_order_stock(order.pk)
            elif session.status == 'complete' and session.payment_status == 'paid':
                mark_order_paid(order.confirmation_code, session.id)
                reconciled += 1
        except stripe.StripeError:
            continue
    return reconciled
