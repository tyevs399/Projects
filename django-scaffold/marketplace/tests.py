import hashlib
import hmac
import json
import time
from datetime import timedelta
from io import StringIO
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib import admin
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Order, OrderItem, Product, ProjectTutorial
from .payments import create_checkout_session, record_webhook_event, reconcile_expired_reservations
from .management.commands.seed_marketplace import PRODUCTS as SEEDED_PRODUCTS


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

    @override_settings(DEBUG=True, STRIPE_SECRET_KEY='', STRIPE_WEBHOOK_SECRET='')
    def test_checkout_records_order_and_decrements_stock(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 2})
        response = self.client.post(reverse('marketplace:checkout'), {
            'customer_name': 'Alex Example',
            'email': 'alex@example.com',
            'address': '12 Market Street',
            'city': 'Portland',
            'state': 'OR',
            'postal_code': '97201',
        })
        order = Order.objects.get()
        self.assertRedirects(response, reverse('marketplace:order_confirmation', args=[order.confirmation_code]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertEqual(order.subtotal, Decimal('50.00'))
        self.assertEqual(order.shipping, Decimal('0.00'))
        self.assertEqual(order.tax, Decimal('0.00'))
        self.assertEqual(order.total, Decimal('50.00'))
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

    def test_external_product_image_urls_are_not_rewritten_as_static(self):
        response = self.client.get(reverse('marketplace:home'))
        self.assertContains(response, 'src="https://example.com/mug.jpg"')
        self.assertNotContains(response, '/static/https%3A')

    def test_policy_pages_are_accessible_and_linked(self):
        for route_name in ('privacy', 'terms', 'shipping', 'returns', 'support'):
            response = self.client.get(reverse(f'marketplace:{route_name}'))
            self.assertEqual(response.status_code, 200)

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

    def test_checkout_rejects_incomplete_address(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})
        data = {
            'customer_name': 'Alex Example',
            'email': 'alex@example.com',
            'address': 'X',
            'city': 'Portland',
            'state': 'OR',
            'postal_code': 'x',
        }
        response = self.client.post(reverse('marketplace:checkout'), data)
        self.assertContains(response, 'Enter a complete street address')
        self.assertContains(response, 'Enter a valid postal code')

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
        ProjectTutorial.objects.create(
            title='Old drone demo',
            slug='prop-guarded-esp32-telemetry-microdrone',
            summary='Old title.',
            introduction='Old tutorial.',
            image_path='marketplace/images/esp32-dev-board.jpg',
        )
        legacy_board = Product.objects.create(
            name='Legacy ESP32-S3 board',
            slug='esp32-s3-iot-lab-board',
            maker='Legacy supplier',
            category=Product.Category.IOT,
            description='Existing catalog entry.',
            price='24.00',
            image_url='https://images.example.com/board.jpg',
            image_alt='Old remote product image',
            stock=3,
        )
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
        self.assertEqual(len(SEEDED_PRODUCTS), 50)
        self.assertEqual(Product.objects.filter(slug__in=[p['slug'] for p in SEEDED_PRODUCTS]).count(), 50)
        board.refresh_from_db()
        self.assertEqual(board.stock, 1)
        self.assertEqual(board.price, Decimal('19.99'))
        legacy_board.refresh_from_db()
        self.assertEqual(legacy_board.stock, 3)
        self.assertEqual(legacy_board.image_url, 'marketplace/images/esp32-dev-board.jpg')
        self.assertIn('Representative', legacy_board.image_alt)
        drone_project = ProjectTutorial.objects.get(slug='esp32-microdrone-telemetry-add-on')
        self.assertIn('not a complete drone kit', drone_project.introduction)
        self.assertIn('flight controller', drone_project.steps[0]['body'])
        self.assertFalse(ProjectTutorial.objects.filter(slug='prop-guarded-esp32-telemetry-microdrone').exists())
        solder_wire = Product.objects.get(slug='lead-free-solder-wire')
        self.assertIn('supplied item is solder wire', solder_wire.image_alt)


class StripePaymentTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Lab board',
            slug='lab-board',
            maker='Test bench',
            category=Product.Category.IOT,
            description='Development board.',
            price=Decimal('25.00'),
            image_url='marketplace/images/esp32-dev-board.jpg',
            image_alt='ESP32 development board',
            stock=4,
        )

    @staticmethod
    def checkout_data():
        return {
            'customer_name': 'Alex Example',
            'email': 'alex@example.com',
            'address': '12 Market Street',
            'city': 'Portland',
            'state': 'OR',
            'postal_code': '97201',
        }

    def create_pending_order(self):
        order = Order.objects.create(
            **self.checkout_data(),
            status=Order.Status.PENDING,
            payment_status=Order.PaymentStatus.PENDING,
            stripe_session_id='cs_test_order',
            reservation_expires_at=timezone.now() - timedelta(minutes=1),
            total=Decimal('25.00'),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )
        self.product.stock = 3
        self.product.save(update_fields=['stock'])
        return order

    @staticmethod
    def checkout_session(order, **overrides):
        session = {
            'id': 'cs_test_order',
            'metadata': {'order_code': str(order.confirmation_code)},
            'client_reference_id': str(order.confirmation_code),
            'payment_status': 'paid',
            'amount_total': 2500,
            'currency': 'usd',
        }
        session.update(overrides)
        return session

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    @patch('marketplace.views.create_checkout_session')
    def test_stripe_checkout_reserves_stock_and_keeps_cart_until_payment(self, create_session):
        create_session.return_value = SimpleNamespace(id='cs_test_new', url='https://checkout.stripe.test/session')
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})

        response = self.client.post(reverse('marketplace:checkout'), self.checkout_data())

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], 'https://checkout.stripe.test/session')
        order = Order.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.client.session['cart'], {str(self.product.id): 1})
        create_session.assert_called_once()

    @override_settings(DEBUG=False, STRIPE_SECRET_KEY='', STRIPE_WEBHOOK_SECRET='')
    def test_missing_stripe_keys_disable_checkout_in_production_mode(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})

        response = self.client.post(reverse('marketplace:checkout'), self.checkout_data())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Checkout is unavailable')
        self.assertNotContains(response, 'Place demo order')
        self.assertFalse(Order.objects.exists())

    @override_settings(STRIPE_SECRET_KEY='sk_live_not_allowed', STRIPE_WEBHOOK_SECRET='whsec_example')
    def test_live_stripe_key_is_rejected_without_creating_order(self):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})

        response = self.client.post(reverse('marketplace:checkout'), self.checkout_data())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stripe test secret key')
        self.assertContains(response, 'Checkout is unavailable')
        self.assertNotContains(response, 'Place demo order')
        self.assertFalse(Order.objects.exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_CURRENCY='usd')
    @patch('marketplace.payments.stripe_client')
    def test_stripe_session_expiry_meets_provider_minimum(self, get_client):
        order = self.create_pending_order()
        order.reservation_expires_at = timezone.now() + timedelta(minutes=30)
        order.save(update_fields=['reservation_expires_at'])
        sessions = SimpleNamespace(create=Mock(return_value=SimpleNamespace(id='cs_test_order')))
        get_client.return_value = SimpleNamespace(
            v1=SimpleNamespace(checkout=SimpleNamespace(sessions=sessions))
        )
        before_create = timezone.now()

        create_checkout_session(
            RequestFactory().get('/checkout/'),
            order,
            [{'product': self.product, 'quantity': 1}],
        )

        expires_at = sessions.create.call_args.args[0]['expires_at']
        self.assertGreaterEqual(expires_at, int((before_create + timedelta(minutes=30)).timestamp()))
        order.refresh_from_db()
        self.assertGreaterEqual(order.reservation_expires_at, before_create + timedelta(minutes=30))

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    @patch('marketplace.views.create_checkout_session', side_effect=ValueError('session unavailable'))
    def test_failed_stripe_session_releases_stock(self, create_session):
        self.client.post(reverse('marketplace:add_to_cart', args=[self.product.id]), {'quantity': 1})

        response = self.client.post(reverse('marketplace:checkout'), self.checkout_data())

        order = Order.objects.get()
        self.product.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'reserved stock has been released')
        self.assertEqual(order.payment_status, Order.PaymentStatus.FAILED)
        self.assertTrue(order.stock_released)
        self.assertEqual(self.product.stock, 4)

    def test_webhook_marks_paid_only_when_order_amount_matches_and_is_idempotent(self):
        order = self.create_pending_order()
        event = {
            'id': 'evt_paid_once',
            'type': 'checkout.session.completed',
            'data': {'object': self.checkout_session(order)},
        }

        self.assertTrue(record_webhook_event(event))
        self.assertFalse(record_webhook_event(event))
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.status, Order.Status.PLACED)
        self.assertEqual(Order.objects.count(), 1)

    def test_webhook_does_not_mark_underpayment_as_paid(self):
        order = self.create_pending_order()
        event = {
            'id': 'evt_underpaid',
            'type': 'checkout.session.completed',
            'data': {'object': self.checkout_session(order, amount_total=2499)},
        }

        record_webhook_event(event)

        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)

    def test_expired_webhook_releases_stock_once(self):
        order = self.create_pending_order()
        event = {
            'id': 'evt_expired_once',
            'type': 'checkout.session.expired',
            'data': {'object': self.checkout_session(order, payment_status='unpaid')},
        }

        self.assertTrue(record_webhook_event(event))
        self.assertFalse(record_webhook_event(event))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.FAILED)
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertTrue(order.stock_released)
        self.assertEqual(self.product.stock, 4)

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    def test_signed_webhook_endpoint_marks_paid_and_handles_retries(self):
        order = self.create_pending_order()
        event = {
            'id': 'evt_signed_paid',
            'object': 'event',
            'type': 'checkout.session.completed',
            'data': {'object': self.checkout_session(order)},
        }
        payload = json.dumps(event, separators=(',', ':')).encode()
        timestamp = int(time.time())
        signed_payload = f'{timestamp}.'.encode() + payload
        signature = hmac.new(b'whsec_example', signed_payload, hashlib.sha256).hexdigest()

        for _ in range(2):
            response = self.client.post(
                reverse('marketplace:stripe_webhook'),
                data=payload,
                content_type='application/json',
                HTTP_STRIPE_SIGNATURE=f't={timestamp},v1={signature}',
            )
            self.assertEqual(response.status_code, 200)

        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    @patch('marketplace.views.stripe_client')
    def test_cancelled_checkout_releases_reservation_and_restores_cart(self, get_client):
        order = self.create_pending_order()
        sessions = SimpleNamespace(
            retrieve=Mock(return_value=SimpleNamespace(
                status='expired',
                payment_status='unpaid',
                id='cs_test_order',
            )),
        )
        get_client.return_value = SimpleNamespace(
            v1=SimpleNamespace(checkout=SimpleNamespace(sessions=sessions))
        )

        response = self.client.get(
            reverse('marketplace:checkout_cancel', args=[order.confirmation_code])
        )

        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertRedirects(response, reverse('marketplace:checkout'))
        self.assertEqual(order.payment_status, Order.PaymentStatus.FAILED)
        self.assertEqual(self.product.stock, 4)
        self.assertEqual(self.client.session['cart'], {str(self.product.id): 1})

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    def test_invalid_webhook_signature_is_rejected(self):
        response = self.client.post(
            reverse('marketplace:stripe_webhook'),
            data=b'{}',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.exists())

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    @patch('marketplace.payments.stripe_client')
    def test_reconciliation_releases_expired_reservation(self, get_client):
        self.create_pending_order()
        sessions = SimpleNamespace(
            retrieve=lambda session_id: SimpleNamespace(status='expired'),
        )
        get_client.return_value = SimpleNamespace(
            v1=SimpleNamespace(checkout=SimpleNamespace(sessions=sessions))
        )

        reconciled = reconcile_expired_reservations()

        self.product.refresh_from_db()
        self.assertEqual(reconciled, 1)
        self.assertEqual(self.product.stock, 4)

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_example')
    @patch('marketplace.payments.stripe_client')
    def test_reconciliation_releases_orphaned_reservation_without_remote_session(self, get_client):
        order = self.create_pending_order()
        order.stripe_session_id = None
        order.save(update_fields=['stripe_session_id'])

        reconciled = reconcile_expired_reservations()

        self.product.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(reconciled, 1)
        self.assertEqual(self.product.stock, 4)
        self.assertTrue(order.stock_released)
        get_client.assert_not_called()
