from decimal import Decimal

from django.contrib import messages
from django.db.models import Count, Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm
from .models import Order, OrderItem, Product, ProjectTutorial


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
	form = CheckoutForm(request.POST or None)
	if request.method == 'POST' and form.is_valid():
		with transaction.atomic():
			products = {p.id: p for p in Product.objects.select_for_update().filter(
				id__in=[item['product'].id for item in items]
			)}
			for item in items:
				product = products[item['product'].id]
				if item['quantity'] > product.stock:
					form.add_error(None, f'{product.name} no longer has enough stock. Please update your bag.')
					break
			else:
				order = Order.objects.create(**form.cleaned_data, total=total)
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
				request.session['cart'] = {}
				return redirect('marketplace:order_confirmation', code=order.confirmation_code)
	return render(request, 'marketplace/checkout.html', {
		'form': form,
		'items': items,
		'total': total,
		'cart_count': sum(item['quantity'] for item in items),
	})


def order_confirmation(request, code):
	order = get_object_or_404(Order.objects.prefetch_related('items'), confirmation_code=code)
	return render(request, 'marketplace/order_confirmation.html', {'order': order, 'cart_count': 0})
