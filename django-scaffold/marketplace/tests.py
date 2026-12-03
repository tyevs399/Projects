from io import StringIO
from decimal import Decimal

from django.contrib import admin
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Order, OrderItem, Product, ProjectTutorial


class MarketplaceFlowTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Test mug',
            slug='test-mug',
            maker='Test studio',
            category=Product.Category.IOT,
            description='A useful handmade mug.',
            price='25.00',
            image_url='https://example.com/mug.jpg',
            image_alt='A test mug',
            stock=4,
        )

    def test_home_lists_products_and_searches_makers(self):
        response = self.client.get(reverse('marketplace:home'), {'q': 'Test studio'})
        self.assertContains(response, 'Test mug')
        self.assertContains(response, 'Test studio')

    def test_checkout_records_order_and_decrements_stock(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 2})
        response = self.client.post(reverse('marketplace:checkout'), {
            'customer_name': 'Alex Example',
            'email': 'alex@example.com',
            'address': '12 Market Street',
            'city': 'Portland',
            'postal_code': '97201',
        })
        order = Order.objects.get()
        self.assertRedirects(response, reverse('marketplace:order_confirmation', args=[order.confirmation_code]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(order.total, 50)
        self.assertEqual(OrderItem.objects.get(order=order).quantity, 2)

    def test_add_to_cart_never_exceeds_stock(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 99})
        response = self.client.get(reverse('marketplace:cart'))
        self.assertContains(response, 'Test mug')
        self.assertContains(response, 'value="4"')

    def test_nested_pages_use_root_relative_static_urls(self):
        self.product.image_url = 'marketplace/images/test-board.jpg'
        self.product.save(update_fields=['image_url'])
        detail = self.client.get(reverse('marketplace:product_detail', args=[self.product.slug]))
        self.assertContains(detail, 'src="/static/marketplace/images/test-board.jpg"')
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})
        cart = self.client.get(reverse('marketplace:cart'))
        self.assertContains(cart, 'src="/static/marketplace/images/test-board.jpg"')
        self.assertContains(cart, 'href="/static/marketplace/site.css"')

    def test_category_counts_hide_empty_categories_and_sort_prices(self):
        Product.objects.create(
            name='Network tester', slug='network-tester', maker='Linecheck',
            category=Product.Category.DIAGNOSTICS, description='Cable testing tool.',
            price='50.00', image_url='marketplace/images/test-tools.jpg',
            image_alt='Network tester', stock=2,
        )
        Product.objects.create(
            name='Unavailable privacy adapter', slug='unavailable-adapter', maker='SafePort',
            category=Product.Category.PRIVACY, description='Currently unavailable.',
            price='10.00', image_url='marketplace/images/test-adapter.jpg',
            image_alt='Adapter', stock=0,
        )
        response = self.client.get(reverse('marketplace:home'), {'sort': 'price_asc'})
        self.assertEqual(
            [product.name for product in response.context['products']],
            ['Test mug', 'Network tester'],
        )
        self.assertContains(response, 'IoT lab')
        self.assertContains(response, 'Network diagnostics')
        self.assertNotContains(response, 'Privacy accessories')

    def test_category_filter_preserves_search_and_sort(self):
        response = self.client.get(reverse('marketplace:home'), {
            'category': Product.Category.IOT,
            'q': 'studio',
            'sort': 'newest',
        })
        self.assertContains(response, 'value="iot"')
        self.assertContains(response, 'value="studio"')
        self.assertContains(response, 'value="newest" selected')
        self.assertEqual(response.context['result_count'], 1)

    def test_project_detail_and_admin_registration(self):
        project = ProjectTutorial.objects.create(
            title='Safe lab project',
            slug='safe-lab-project',
            summary='A short project.',
            introduction='Build this on your own bench.',
            image_path='marketplace/images/esp32-dev-board.jpg',
            steps=[{'title': 'Connect', 'body': 'Connect with power off.'}],
            safety_note='Use only your own equipment.',
        )
        project.products.add(self.product)
        response = self.client.get(reverse('marketplace:project_detail', args=[project.slug]))
        self.assertContains(response, 'Connect')
        self.assertContains(response, 'Test mug')
        self.assertIn(ProjectTutorial, admin.site._registry)

    def test_seed_command_preserves_inventory_and_supplies_drone_prerequisites(self):
        board, _ = Product.objects.update_or_create(
            slug='esp32-dev-board',
            defaults={
                'name': 'My ESP32 board',
                'maker': 'My supplier',
                'category': Product.Category.IOT,
                'description': 'Catalog override.',
                'price': '19.99',
                'image_url': 'marketplace/images/esp32-dev-board.jpg',
                'image_alt': 'ESP32 board',
                'stock': 1,
            },
        )
        call_command('seed_marketplace', stdout=StringIO())
        board.refresh_from_db()
        self.assertEqual(board.stock, 1)
        self.assertEqual(board.price, Decimal('19.99'))
        drone_project = ProjectTutorial.objects.get(slug='esp32-microdrone-telemetry-add-on')
        self.assertIn('not a complete drone kit', drone_project.introduction)
        self.assertIn('flight controller', drone_project.steps[0]['body'])
