import requests
import json
import uuid
import time
from django.conf import settings

class AnchorService:
    def __init__(self):
        self.api_key = settings.ANCHOR_API_KEY
        self.base_url = settings.ANCHOR_BASE_URL
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}',
            'X-API-Key': self.api_key,
        }
        self._api_available = self._check_api_availability()
        
        if self._api_available:
            print("🔗 REAL Anchor API Mode: API is reachable")
        else:
            print("🎯 MOCK Anchor API Mode: API unavailable, using mock data")
    
    def _check_api_availability(self):
        """Check if Anchor API is reachable"""
        try:
            # Quick connection test
            response = requests.get(f"{self.base_url}/", timeout=5, verify=False)
            return response.status_code < 500
        except:
            return False
    
    def create_customer(self, customer_data):
        """
        Smart customer creation: tries real API, falls back to mock
        """
        # Try real API first if available
        if self._api_available:
            real_result = self._create_customer_real(customer_data)
            if real_result['success']:
                return real_result
            else:
                print(f"⚠️ Real API failed, falling back to mock: {real_result.get('error')}")
                # Update availability status
                self._api_available = False
        
        # Use mock as fallback
        return self._create_customer_mock(customer_data)
    
    def _create_customer_real(self, customer_data):
        """Try to create customer using real Anchor API"""
        url = f"{self.base_url}/customers"
        
        payload = {
            'name': customer_data['name'],
            'email': customer_data['email'],
            'walletAddress': customer_data['wallet_address'],
            'metadata': customer_data.get('metadata', {})
        }
        
        try:
            print("🚀 Attempting real Anchor API...")
            response = requests.post(
                url, 
                json=payload, 
                headers=self.headers, 
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                print("✅ Real Anchor API Success!")
                return {
                    'success': True,
                    'anchor_customer_id': result.get('id'),
                    'transaction_signature': result.get('signature'),
                    'data': result,
                    'status_code': response.status_code,
                    'mode': 'real'
                }
            else:
                error_msg = f"HTTP {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg = error_data.get('message', error_msg)
                except:
                    pass
                return {
                    'success': False,
                    'error': error_msg,
                    'status_code': response.status_code
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_customer_mock(self, customer_data):
        """Create mock customer for development"""
        print("🎯 Using mock Anchor API...")
        
        # Simulate processing time
        time.sleep(0.5)
        
        mock_id = f"cust_{uuid.uuid4().hex[:16]}"
        transaction_sig = f"sig_{uuid.uuid4().hex[:32]}"
        
        return {
            'success': True,
            'anchor_customer_id': mock_id,
            'transaction_signature': transaction_sig,
            'data': {
                'id': mock_id,
                'name': customer_data['name'],
                'email': customer_data['email'],
                'walletAddress': customer_data['wallet_address'],
                'status': 'active',
                'createdAt': int(time.time()),
                'metadata': customer_data.get('metadata', {}),
                'is_mock': True
            },
            'status_code': 201,
            'mode': 'mock',
            'message': 'Customer created in mock mode (real API unavailable)'
        }
    
    def get_customer(self, anchor_customer_id):
        """Get customer with real API fallback to mock"""
        if self._api_available:
            try:
                url = f"{self.base_url}/customers/{anchor_customer_id}"
                response = requests.get(url, headers=self.headers, timeout=30)
                response.raise_for_status()
                return {
                    'success': True,
                    'data': response.json(),
                    'mode': 'real'
                }
            except:
                pass
        
        # Fallback to mock
        return {
            'success': True,
            'data': {
                'id': anchor_customer_id,
                'name': 'Mock Customer',
                'status': 'active',
                'is_mock': True
            },
            'mode': 'mock'
        }

# Service instance
anchor_service = AnchorService()