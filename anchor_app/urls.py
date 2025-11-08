from django.urls import path
from . import views

urlpatterns = [
    path('customers/', views.create_customer, name='create-customer'),
    path('customers/list/', views.list_customers, name='list-customers'),
    path('customers/<uuid:customer_id>/', views.get_customer, name='get-customer'),
    path('webhooks/anchor/', views.anchor_webhook, name='anchor-webhook'),
    path('health/', views.health_check, name='health-check'),
]