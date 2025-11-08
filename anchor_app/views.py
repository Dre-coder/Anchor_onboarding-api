from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db import transaction

from .models import Customer, CustomerActivity
from .serializers import (
    CustomerSerializer, 
    CreateCustomerSerializer, 
    AnchorWebhookSerializer
)
from .services import anchor_service

@api_view(['POST'])
@permission_classes([AllowAny])
def create_customer(request):
    """
    Create a new customer and sync with Anchor API
    """
    serializer = CreateCustomerSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'error': 'Invalid data',
            'details': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        with transaction.atomic():
            # Create customer in local database first
            customer = Customer.objects.create(
                name=serializer.validated_data['name'],
                email=serializer.validated_data['email'],
                wallet_address=serializer.validated_data['wallet_address'],
                metadata=serializer.validated_data.get('metadata', {})
            )
            
            # Create customer in Anchor
            anchor_data = {
                'name': customer.name,
                'email': customer.email,
                'wallet_address': customer.wallet_address,
                'metadata': {
                    'local_customer_id': str(customer.id),
                    **customer.metadata
                }
            }
            
            anchor_result = anchor_service.create_customer(anchor_data)
            
            if anchor_result['success']:
                # Update local customer with Anchor data
                customer.anchor_customer_id = anchor_result['anchor_customer_id']
                customer.transaction_signature = anchor_result.get('transaction_signature')
                
                # Store which mode was used
                if anchor_result.get('mode') == 'mock':
                    customer.metadata['creation_mode'] = 'mock'
                    customer.metadata['mock_reason'] = 'Anchor API unavailable'
                else:
                    customer.metadata['creation_mode'] = 'real'
                
                customer.save()
                
                # Log activity
                CustomerActivity.objects.create(
                    customer=customer,
                    activity_type='CUSTOMER_CREATED',
                    description='Customer created successfully in Anchor',
                    metadata=anchor_result['data']
                )
                
                response_data = {
                    'success': True,
                    'customer_id': str(customer.id),
                    'anchor_customer_id': customer.anchor_customer_id,
                    'transaction_signature': customer.transaction_signature,
                    'message': 'Customer created successfully'
                }
                
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                # Anchor creation failed - mark customer as inactive
                customer.is_active = False
                customer.save()
                
                CustomerActivity.objects.create(
                    customer=customer,
                    activity_type='ANCHOR_CREATION_FAILED',
                    description=f'Failed to create customer in Anchor: {anchor_result["error"]}',
                    metadata={'error': anchor_result['error']}
                )
                
                return Response({
                    'success': False,
                    'error': 'Failed to create customer in Anchor',
                    'anchor_error': anchor_result['error'],
                    'local_customer_id': str(customer.id)
                }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
                
    except Exception as e:
        return Response({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def get_customer(request, customer_id):
    """
    Get customer details
    """
    try:
        customer = Customer.objects.get(id=customer_id)
        serializer = CustomerSerializer(customer)
        
        return Response({
            'success': True,
            'customer': serializer.data
        })
        
    except Customer.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Customer not found'
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([AllowAny])
def list_customers(request):
    """
    List all customers with pagination
    """
    customers = Customer.objects.filter(is_active=True).order_by('-created_at')
    
    # Simple pagination
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 20))
    
    start_index = (page - 1) * page_size
    end_index = start_index + page_size
    
    paginated_customers = customers[start_index:end_index]
    serializer = CustomerSerializer(paginated_customers, many=True)
    
    return Response({
        'success': True,
        'customers': serializer.data,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': customers.count(),
            'has_next': end_index < customers.count()
        }
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def anchor_webhook(request):
    """
    Handle webhooks from Anchor
    """
    serializer = AnchorWebhookSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response({
            'success': False,
            'error': 'Invalid webhook data'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    webhook_data = serializer.validated_data
    event_type = webhook_data['event_type']
    anchor_customer_id = webhook_data['customer_id']
    
    try:
        # Find customer by Anchor ID
        customer = Customer.objects.get(anchor_customer_id=anchor_customer_id)
        
        # Log webhook activity
        CustomerActivity.objects.create(
            customer=customer,
            activity_type=f'WEBHOOK_{event_type}',
            description=f'Webhook received: {event_type}',
            metadata=webhook_data
        )
        
        # Handle different webhook events
        if event_type == 'customer.updated':
            # Sync customer data from Anchor
            anchor_result = anchor_service.get_customer(anchor_customer_id)
            if anchor_result['success']:
                # Update local customer data if needed
                pass
        
        return Response({'success': True}, status=status.HTTP_200_OK)
        
    except Customer.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Customer not found for webhook'
        }, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        return Response({
            'success': False,
            'error': f'Webhook processing error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    Health check endpoint
    """
    return Response({
        'status': 'healthy',
        'service': 'Django Anchor API'
    })