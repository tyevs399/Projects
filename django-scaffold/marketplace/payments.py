from datetime import timedelta
from decimal import Decimal

import stripe
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Order, OrderItem, Product, StripeWebhookEvent
from .notifications import send_order_receipt


RESERVATION_MINUTES = 35


def stripe_is_configured():
    return (
        settings.STRIPE_SECRET_KEY.startswith('sk_test_')
        and settings.STRIPE_WEBHOOK_SECRET.startswith('whsec_')
    )


def demo_checkout_is_available():
    return (
        settings.DEBUG
        and not settings.STRIPE_SECRET_KEY
        and not settings.STRIPE_WEBHOOK_SECRET
    )


def stripe_configuration_is_partial():
    has_configuration = bool(settings.STRIPE_SECRET_KEY or settings.STRIPE_WEBHOOK_SECRET)
    return (has_configuration and not stripe_is_configured()) or (
        not has_configuration and not demo_checkout_is_available()
    )


def stripe_client():
    if not settings.STRIPE_SECRET_KEY.startswith('sk_test_'):
        raise RuntimeError('A Stripe test-mode secret key (sk_test_) is required.')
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
    minimum_expiry = timezone.now() + timedelta(minutes=31)
    if order.reservation_expires_at < minimum_expiry:
        order.reservation_expires_at = minimum_expiry
        order.save(update_fields=['reservation_expires_at'])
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
        send_order_receipt(order)
        return order


def session_identifies_order(order, session):
    session_id = session.get('id')
    metadata = session.get('metadata') or {}
    order_code = metadata.get('order_code') or session.get('client_reference_id')
    return (
        bool(session_id)
        and str(order.confirmation_code) == str(order_code)
        and (not order.stripe_session_id or order.stripe_session_id == session_id)
    )


def session_payment_matches_order(order, session):
    try:
        amount_total = int(session.get('amount_total'))
    except (TypeError, ValueError):
        return False
    expected_amount = int((order.total * Decimal('100')).quantize(Decimal('1')))
    return (
        session_identifies_order(order, session)
        and amount_total == expected_amount
        and str(session.get('currency', '')).lower() == settings.STRIPE_CURRENCY
        and session.get('payment_status') == 'paid'
    )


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
    metadata = session.get('metadata') or {}
    order_code = metadata.get('order_code') or session.get('client_reference_id')
    if not order_code:
        return
    order = Order.objects.filter(confirmation_code=order_code).first()
    if not order or not session_identifies_order(order, session):
        return
    if event_type in ('checkout.session.completed', 'checkout.session.async_payment_succeeded'):
        if session_payment_matches_order(order, session):
            mark_order_paid(order.confirmation_code, session.get('id'))
    elif event_type in ('checkout.session.expired', 'checkout.session.async_payment_failed'):
        release_order_stock(order.pk)
    elif event_type in ('charge.refunded', 'refund.updated'):
        if order.payment_status == Order.PaymentStatus.PAID:
            order.payment_status = Order.PaymentStatus.REFUNDED
            order.status = Order.Status.REFUNDED
            order.save(update_fields=['payment_status', 'status'])
            send_order_receipt(order)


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
    expired_orders = Order.objects.filter(
        payment_status=Order.PaymentStatus.PENDING,
        reservation_expires_at__lte=timezone.now(),
    )
    reconciled = 0
    for order in expired_orders.iterator():
        if not order.stripe_session_id:
            reconciled += release_order_stock(order.pk)
            continue
        client = stripe_client()
        session = client.v1.checkout.sessions.retrieve(order.stripe_session_id)
        if session.status == 'open':
            session = client.v1.checkout.sessions.expire(order.stripe_session_id)
        if session.status == 'expired':
            reconciled += release_order_stock(order.pk)
        elif session.status == 'complete' and session_payment_matches_order(order, session):
            mark_order_paid(order.confirmation_code, session.id)
            reconciled += 1
    return reconciled
