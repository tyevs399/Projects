from django.urls import path

from . import views

app_name = 'marketplace'

urlpatterns = [
    path('privacy/', views.policy_page, {'page': 'privacy'}, name='privacy'),
    path('terms/', views.policy_page, {'page': 'terms'}, name='terms'),
    path('shipping/', views.policy_page, {'page': 'shipping'}, name='shipping'),
    path('returns/', views.policy_page, {'page': 'returns'}, name='returns'),
    path('support/', views.policy_page, {'page': 'support'}, name='support'),
    path('', views.home, name='home'),
    path('projects/', views.project_list, name='project_list'),
    path('projects/<slug:slug>/', views.project_detail, name='project_detail'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:product_id>/', views.update_cart, name='update_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/cancel/<uuid:code>/', views.checkout_cancel, name='checkout_cancel'),
    path('orders/<uuid:code>/', views.order_confirmation, name='order_confirmation'),
    path('webhooks/stripe/', views.stripe_webhook, name='stripe_webhook'),
]