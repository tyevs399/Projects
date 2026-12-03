import uuid

from django.utils import timezone
from django.db import models
from django.urls import reverse


class Product(models.Model):
	class Category(models.TextChoices):
		AUTH = 'auth', 'Security keys'
		DIAGNOSTICS = 'diagnostics', 'Network diagnostics'
		IOT = 'iot', 'IoT lab'
		BENCH = 'bench', 'Soldering & bench'
		PRIVACY = 'privacy', 'Privacy accessories'

	name = models.CharField(max_length=140)
	slug = models.SlugField(unique=True)
	maker = models.CharField(max_length=100)
	category = models.CharField(max_length=20, choices=Category.choices)
	description = models.TextField()
	price = models.DecimalField(max_digits=8, decimal_places=2)
	image_url = models.CharField(max_length=255)
	image_alt = models.CharField(max_length=180)
	stock = models.PositiveIntegerField(default=10)
	featured = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-featured', 'name']

	def __str__(self):
		return self.name

	def get_absolute_url(self):
		return reverse('marketplace:product_detail', args=[self.slug])


class Order(models.Model):
	class Status(models.TextChoices):
		PENDING = 'pending', 'Pending payment'
		PLACED = 'placed', 'Placed'
		PROCESSING = 'processing', 'Processing'
		SHIPPED = 'shipped', 'Shipped'
		DELIVERED = 'delivered', 'Delivered'
		FULFILLED = 'fulfilled', 'Fulfilled'
		CANCELLED = 'cancelled', 'Cancelled'
		REFUNDED = 'refunded', 'Refunded'
		FAILED = 'failed', 'Failed'

	class PaymentStatus(models.TextChoices):
		DEMO = 'demo', 'Demo (not paid)'
		PENDING = 'pending', 'Pending'
		PAID = 'paid', 'Paid'
		FAILED = 'failed', 'Failed'
		REFUNDED = 'refunded', 'Refunded'

	confirmation_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
	customer_name = models.CharField(max_length=120)
	email = models.EmailField()
	address = models.CharField(max_length=220)
	city = models.CharField(max_length=100)
	postal_code = models.CharField(max_length=24)
	state = models.CharField(max_length=50, blank=True)
	country = models.CharField(max_length=2, default='US')
	status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLACED)
	payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.DEMO)
	stripe_session_id = models.CharField(max_length=255, blank=True, null=True, unique=True)
	reservation_expires_at = models.DateTimeField(null=True, blank=True)
	stock_released = models.BooleanField(default=False)
	subtotal = models.DecimalField(max_digits=9, decimal_places=2, default='0.00')
	shipping = models.DecimalField(max_digits=9, decimal_places=2, default='0.00')
	tax = models.DecimalField(max_digits=9, decimal_places=2, default='0.00')
	total = models.DecimalField(max_digits=9, decimal_places=2)
	tracking_number = models.CharField(max_length=100, blank=True)
	tracking_url = models.URLField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f'Order {self.confirmation_code}'


class StripeWebhookEvent(models.Model):
	event_id = models.CharField(max_length=255, unique=True)
	event_type = models.CharField(max_length=120)
	received_at = models.DateTimeField(default=timezone.now)
	processed = models.BooleanField(default=False)

	class Meta:
		ordering = ['-received_at']

	def __str__(self):
		return f'{self.event_type}: {self.event_id}'


class OrderItem(models.Model):
	order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
	product = models.ForeignKey(Product, on_delete=models.PROTECT)
	product_name = models.CharField(max_length=140)
	unit_price = models.DecimalField(max_digits=8, decimal_places=2)
	quantity = models.PositiveIntegerField()

	@property
	def line_total(self):
		return self.unit_price * self.quantity


class ProjectTutorial(models.Model):
	class Difficulty(models.TextChoices):
		BEGINNER = 'beginner', 'Beginner'
		INTERMEDIATE = 'intermediate', 'Intermediate'

	title = models.CharField(max_length=160)
	slug = models.SlugField(unique=True)
	summary = models.CharField(max_length=240)
	introduction = models.TextField()
	difficulty = models.CharField(max_length=16, choices=Difficulty.choices, default=Difficulty.BEGINNER)
	duration_minutes = models.PositiveSmallIntegerField(default=30)
	image_path = models.CharField(max_length=255)
	steps = models.JSONField(default=list)
	safety_note = models.TextField(blank=True)
	products = models.ManyToManyField(Product, blank=True, related_name='project_tutorials')
	featured = models.BooleanField(default=False)

	class Meta:
		ordering = ['-featured', 'title']

	def __str__(self):
		return self.title
