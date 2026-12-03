from decimal import Decimal

import stripe
from django.contrib import messages
from django.conf import settings
from django.db.models import Count, Q
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .forms import CheckoutForm
from .models import Order, OrderItem, Product, ProjectTutorial
from .notifications import send_order_receipt
from .payments import (
	create_checkout_session,
	demo_checkout_is_available,
	mark_order_paid,
	record_webhook_event,
	reservation_expiry,
	release_order_stock,
	session_payment_matches_order,
	stripe_client,
	stripe_configuration_is_partial,
	stripe_is_configured,
)


def _cart_items(request):
	cart_data = request.session.get('cart', {})
	products = Product.objects.filter(id__in=cart_data.keys())
	items = []
	for product in products:
		quantity = min(int(cart_data.get(str(product.id), 0)), product.stock)
		if quantity:
			items.append({'product': product, 'quantity': quantity, 'line_total': product.price * quantity})
	return items


def _cart_summary(request):
	items = _cart_items(request)
	return items, sum((item['line_total'] for item in items), Decimal('0.00'))


POLICY_COPY = {
	'privacy': ('Privacy', 'Blue Trestle collects only information needed to process a checkout, provide order support, and meet legal or payment obligations. Do not submit payment-card details through this form. We do not sell personal information.'),
	'terms': ('Terms', 'Use this prototype only for lawful defensive security, authorized testing, electronics, and educational purposes. Orders are not accepted for fulfillment until the launch owner confirms supplier, tax, shipping, warranty, and refund readiness.'),
	'shipping': ('Shipping', 'Live shipping rates, origins, carriers, delivery promises, and fulfillment responsibilities are not yet configured. Checkout does not add a shipping charge until those operations are verified.'),
	'returns': ('Returns and refunds', 'No live refund promise is active until the legal seller, return window, return shipping responsibility, warranty owner, and refund process are configured and published.'),
	'support': ('Support', 'For prototype questions, do not send passwords, private keys, card details, or sensitive network information. Use the order reference and general issue description.'),
}


def policy_page(request, page):
	title, copy = POLICY_COPY[page]
	items, _ = _cart_summary(request)
	return render(request, 'marketplace/policy.html', {
		'title': title,
		'copy': copy,
		'cart_count': sum(item['quantity'] for item in items),
	})


def home(request):
	products = Product.objects.filter(stock__gt=0)
	category = request.GET.get('category', '')
	search = request.GET.get('q', '').strip()
	sort = request.GET.get('sort', 'featured')
	valid_category = category if category in Product.Category.values else ''
	if valid_category:
		products = products.filter(category=valid_category)
	if search:
		products = products.filter(Q(name__icontains=search) | Q(maker__icontains=search))
	sort_options = {
		'featured': ['-featured', 'name'],
		'price_asc': ['price', 'name'],
		'price_desc': ['-price', 'name'],
		'newest': ['-created_at', 'name'],
	}
	if sort not in sort_options:
		sort = 'featured'
	products = products.order_by(*sort_options[sort])
	category_counts = dict(
		Product.objects.filter(stock__gt=0)
		.values('category')
		.annotate(total=Count('id'))
		.values_list('category', 'total')
	)
	categories = [
		{'value': value, 'label': label, 'count': category_counts.get(value, 0)}
		for value, label in Product.Category.choices
		if category_counts.get(value, 0)
	]
	items, _ = _cart_summary(request)
	return render(request, 'marketplace/home.html', {
		'products': products,
		'categories': categories,
		'active_category': valid_category,
		'search_query': search,
		'active_sort': sort,
		'result_count': products.count(),
		'cart_count': sum(item['quantity'] for item in items),
	})


def product_detail(request, slug):
	product = get_object_or_404(Product, slug=slug)
	items, _ = _cart_summary(request)
	return render(request, 'marketplace/product_detail.html', {
		'product': product,
		'cart_count': sum(item['quantity'] for item in items),
	})


def project_list(request):
	items = _cart_items(request)
	return render(request, 'marketplace/projects.html', {
		'projects': ProjectTutorial.objects.prefetch_related('products'),
		'cart_count': sum(item['quantity'] for item in items),
	})


def project_detail(request, slug):
	project = get_object_or_404(
		ProjectTutorial.objects.prefetch_related('products'), slug=slug
	)
	items = _cart_items(request)
	return render(request, 'marketplace/project_detail.html', {
		'project': project,
		'cart_count': sum(item['quantity'] for item in items),
	})


@require_POST
def add_to_cart(request, product_id):
	product = get_object_or_404(Product, pk=product_id)
	cart_data = request.session.get('cart', {})
	key = str(product.id)
	quantity = max(1, int(request.POST.get('quantity', 1)))
	cart_data[key] = min(cart_data.get(key, 0) + quantity, product.stock)
	request.session['cart'] = cart_data
	messages.success(request, f'{product.name} added to your bag.')
	return redirect(request.POST.get('next') or 'marketplace:cart')


@require_POST
def update_cart(request, product_id):
	product = get_object_or_404(Product, pk=product_id)
	cart_data = request.session.get('cart', {})
	key = str(product.id)
	quantity = int(request.POST.get('quantity', 0))
	if quantity <= 0:
		cart_data.pop(key, None)
	else:
		cart_data[key] = min(quantity, product.stock)
	request.session['cart'] = cart_data
	return redirect('marketplace:cart')


def cart(request):
	items, total = _cart_summary(request)
	return render(request, 'marketplace/cart.html', {
		'items': items,
		'total': total,
		'cart_count': sum(item['quantity'] for item in items),
	})


def checkout(request):
	items, total = _cart_summary(request)
	if not items:
		messages.info(request, 'Your bag is empty. Find something made with care.')
		return redirect('marketplace:home')
	if request.GET.get('cancelled'):
		messages.info(request, 'Payment was not completed. Your bag is ready to try again.')
	form = CheckoutForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		stripe_ready = stripe_is_configured()
		demo_ready = demo_checkout_is_available()
		if stripe_configuration_is_partial():
			form.add_error(None, 'Checkout is unavailable. Configure a Stripe test secret key and webhook signing secret.')
		elif not stripe_ready and not demo_ready:
			form.add_error(None, 'Checkout is unavailable. Stripe test configuration or development demo mode is required.')
		else:
			order = None
			with transaction.atomic():
				products = {p.id: p for p in Product.objects.select_for_update().filter(
					id__in=[item['product'].id for item in items]
				).order_by('id')}
				for item in items:
					product = products[item['product'].id]
					if item['quantity'] > product.stock:
						form.add_error(None, f'{product.name} no longer has enough stock. Please update your bag.')
						break
				else:
					order = Order.objects.create(
						**form.cleaned_data,
						subtotal=total,
						shipping=Decimal('0.00'),
						tax=Decimal('0.00'),
						total=total,
						status=Order.Status.PENDING if stripe_ready else Order.Status.PLACED,
						payment_status=Order.PaymentStatus.PENDING if stripe_ready else Order.PaymentStatus.DEMO,
						reservation_expires_at=reservation_expiry() if stripe_ready else None,
					)
					for item in items:
						product = products[item['product'].id]
						OrderItem.objects.create(
							order=order,
							product=product,
							product_name=product.name,
							unit_price=product.price,
							quantity=item['quantity'],
						)
						product.stock -= item['quantity']
						product.save(update_fields=['stock'])
			if order and stripe_ready:
				try:
					session = create_checkout_session(request, order, items)
					order.stripe_session_id = session.id
					order.save(update_fields=['stripe_session_id'])
				except (stripe.StripeError, ValueError, RuntimeError):
					release_order_stock(order.pk)
					form.add_error(None, 'Stripe checkout could not be started. Your reserved stock has been released; please try again.')
				else:
					return redirect(session.url)
			elif order:
				request.session['cart'] = {}
				send_order_receipt(order)
				return redirect('marketplace:order_confirmation', code=order.confirmation_code)
	return render(request, 'marketplace/checkout.html', {
		'form': form,
		'items': items,
		'total': total,
		'stripe_enabled': stripe_is_configured(),
		'demo_enabled': demo_checkout_is_available(),
		'stripe_config_error': stripe_configuration_is_partial(),
		'cart_count': sum(item['quantity'] for item in items),
	})


def order_confirmation(request, code):
	order = get_object_or_404(Order.objects.prefetch_related('items'), confirmation_code=code)
	session_id = request.GET.get('session_id', '')
	if session_id and stripe_is_configured() and session_id == order.stripe_session_id:
		try:
			session = stripe_client().v1.checkout.sessions.retrieve(session_id)
			if session.status == 'complete' and session_payment_matches_order(order, session):
				mark_order_paid(order.confirmation_code, session.id)
				request.session['cart'] = {}
		except stripe.StripeError:
			messages.warning(request, 'We could not verify the payment yet. This page will show the latest status when refreshed.')
	order.refresh_from_db()
	return render(request, 'marketplace/order_confirmation.html', {'order': order, 'cart_count': 0})


def checkout_cancel(request, code):
	order = get_object_or_404(Order, confirmation_code=code)
	if order.payment_status == Order.PaymentStatus.PAID:
		return redirect('marketplace:order_confirmation', code=order.confirmation_code)
	if order.payment_status == Order.PaymentStatus.PENDING and order.stripe_session_id:
		try:
			client = stripe_client()
			session = client.v1.checkout.sessions.retrieve(order.stripe_session_id)
			if session.status == 'open':
				session = client.v1.checkout.sessions.expire(order.stripe_session_id)
			if session.status == 'expired':
				release_order_stock(order.pk)
				cart_data = request.session.get('cart', {})
				for item in order.items.all():
					key = str(item.product_id)
					cart_data[key] = cart_data.get(key, 0) + item.quantity
				request.session['cart'] = cart_data
				messages.info(request, 'Payment was cancelled. Your items are back in your bag.')
			done = session.status == 'complete' and session_payment_matches_order(order, session)
			if done:
				mark_order_paid(order.confirmation_code, session.id)
				return redirect('marketplace:order_confirmation', code=order.confirmation_code)
		except stripe.StripeError:
			messages.error(request, 'We could not confirm cancellation with Stripe. Your items remain reserved until the session expires.')
	return redirect('marketplace:checkout')


@csrf_exempt
@require_POST
def stripe_webhook(request):
	if not stripe_is_configured():
		return HttpResponse(status=503)
	try:
		event = stripe.Webhook.construct_event(
			request.body,
			request.headers.get('Stripe-Signature', ''),
			settings.STRIPE_WEBHOOK_SECRET,
		)
	except (ValueError, stripe.SignatureVerificationError):
		return HttpResponseBadRequest('Invalid Stripe webhook signature or payload.')
	try:
		record_webhook_event(event)
	except (KeyError, ValueError):
		return HttpResponseBadRequest('Malformed Stripe event.')
	return HttpResponse(status=200)
