from django.contrib import admin

from .models import Order, OrderItem, Product, ProjectTutorial


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
	list_display = ['name', 'maker', 'category', 'price', 'stock', 'featured']
	list_filter = ['category', 'featured']
	search_fields = ['name', 'maker']
	prepopulated_fields = {'slug': ['name']}


class OrderItemInline(admin.TabularInline):
	model = OrderItem
	extra = 0
	readonly_fields = ['product', 'product_name', 'unit_price', 'quantity']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
	list_display = ['confirmation_code', 'customer_name', 'email', 'status', 'payment_status', 'total', 'created_at']
	list_filter = ['status', 'payment_status', 'created_at']
	search_fields = ['confirmation_code', 'customer_name', 'email']
	inlines = [OrderItemInline]


@admin.register(ProjectTutorial)
class ProjectTutorialAdmin(admin.ModelAdmin):
	list_display = ['title', 'difficulty', 'duration_minutes', 'featured']
	list_filter = ['difficulty', 'featured']
	search_fields = ['title', 'summary']
	prepopulated_fields = {'slug': ['title']}
