import requests
import json

# Customer data with metadata
customer_data = {
    "name": "Business Customer",
    "email": "business@company.com",
    "wallet_address": "business_wallet_123",
    "metadata": {
        "company": "Enterprise Corp",
        "tier": "enterprise",
        "plan": "annual",
        "users": 50
    }
}

try:
    # Send POST request
    response = requests.post(
        "http://127.0.0.1:8000/api/customers/",
        json=customer_data,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status Code: {response.status_code}")
    print("Response:")
    print(json.dumps(response.json(), indent=2))
    
except Exception as e:
    print(f"Error: {e}")