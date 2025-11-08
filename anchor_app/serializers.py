from rest_framework import serializers
from .models import Customer, CustomerActivity

class CustomerActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerActivity
        fields = ['activity_type', 'description', 'metadata', 'created_at']

class CustomerSerializer(serializers.ModelSerializer):
    activities = CustomerActivitySerializer(many=True, read_only=True)
    
    class Meta:
        model = Customer
        fields = [
            'id', 'anchor_customer_id', 'name', 'email', 'wallet_address',
            'created_at', 'updated_at', 'metadata', 'transaction_signature',
            'is_active', 'activities'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'anchor_customer_id']

class CreateCustomerSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    wallet_address = serializers.CharField(max_length=255)
    metadata = serializers.JSONField(required=False, default=dict)

class AnchorWebhookSerializer(serializers.Serializer):
    event_type = serializers.CharField()
    customer_id = serializers.CharField()
    data = serializers.JSONField()
    signature = serializers.CharField(required=False)