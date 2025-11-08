from django.contrib import admin
from .models import Customer, CustomerActivity

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'wallet_address', 'anchor_customer_id', 'created_at', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'email', 'wallet_address', 'anchor_customer_id']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(CustomerActivity)
class CustomerActivityAdmin(admin.ModelAdmin):
    list_display = ['customer', 'activity_type', 'created_at']
    list_filter = ['activity_type', 'created_at']
    search_fields = ['customer__name', 'customer__email', 'activity_type']
    readonly_fields = ['created_at']