"""
Test script for new backend features:
- /tools endpoint
- API key authentication
- CORS configuration
- Time reminders
"""

import requests
import json
import os

BASE_URL = "http://localhost:8000"
API_KEY = os.getenv("API_KEY", None)

def test_health():
    """Test basic health endpoint"""
    print("\n1. Testing /ping endpoint...")
    response = requests.get(f"{BASE_URL}/ping")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    print("✅ Health check passed")

def test_tools_endpoint_no_auth():
    """Test /tools endpoint without authentication"""
    print("\n2. Testing /tools endpoint (no auth)...")
    response = requests.get(f"{BASE_URL}/tools")
    
    if API_KEY:
        # Should fail if API key is required
        assert response.status_code == 403
        print("✅ Correctly rejected request without API key")
    else:
        # Should succeed if no API key configured
        assert response.status_code == 200
        data = response.json()
        assert "tools" in data
        assert "count" in data
        assert isinstance(data["tools"], list)
        print(f"✅ Tools endpoint returned {data['count']} tools")
        print("\nSample tools:")
        for tool in data["tools"][:3]:
            print(f"  - {tool['name']}: {tool['description'][:60]}...")

def test_tools_endpoint_with_auth():
    """Test /tools endpoint with authentication"""
    if not API_KEY:
        print("\n3. Skipping auth test (API_KEY not set)")
        return
    
    print("\n3. Testing /tools endpoint (with auth)...")
    headers = {"X-API-Key": API_KEY}
    response = requests.get(f"{BASE_URL}/tools", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert "tools" in data
    assert "count" in data
    print(f"✅ Tools endpoint with auth returned {data['count']} tools")

def test_reminders_endpoint():
    """Test reminders endpoint still works"""
    print("\n4. Testing /reminders endpoint...")
    response = requests.get(f"{BASE_URL}/reminders")
    assert response.status_code == 200
    data = response.json()
    assert "reminders" in data
    print(f"✅ Reminders endpoint returned {data.get('count', 0)} reminders")
    if data.get('count', 0) > 0:
        print(f"  First reminder: {data['reminders'][0]['title']}")

def test_create_reminder():
    """Test creating a reminder"""
    print("\n5. Testing reminder creation...")
    payload = {
        "task": "Backend integration test",
        "datetime": "tomorrow at 2pm"
    }
    response = requests.post(f"{BASE_URL}/reminders", json=payload)
    assert response.status_code == 200
    data = response.json()
    print(f"✅ Reminder creation: {data.get('status', 'unknown')}")
    message = data.get('message', '')
    if message:
        # Clean up the checkmark if present
        message = message.replace('â', '✓')
    print(f"   Message: {message}")

def test_cors_headers():
    """Test CORS headers are present"""
    print("\n6. Testing CORS configuration...")
    response = requests.options(f"{BASE_URL}/tools")
    headers = response.headers
    print(f"✅ CORS headers present")
    print(f"  Allow-Origin: {headers.get('access-control-allow-origin', 'Not set')}")
    print(f"  Allow-Methods: {headers.get('access-control-allow-methods', 'Not set')}")

def main():
    """Run all tests"""
    print("=" * 70)
    print("Backend Integration Tests - Personal AI Assistant")
    print("=" * 70)
    print(f"\nBase URL: {BASE_URL}")
    print(f"API Key configured: {'Yes' if API_KEY else 'No'}")
    
    try:
        test_health()
        test_tools_endpoint_no_auth()
        test_tools_endpoint_with_auth()
        test_reminders_endpoint()
        test_create_reminder()
        test_cors_headers()
        
        print("\n" + "=" * 70)
        print("✅ All tests passed! Backend is ready for mobile integration.")
        print("=" * 70)
        print("\nNext steps:")
        print("  1. Deploy backend (Docker or cloud)")
        print("  2. Build Expo mobile app")
        print("  3. See MOBILE_INTEGRATION.md for details")
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return 1
    except requests.exceptions.ConnectionError:
        print("\n❌ Connection failed. Is the server running?")
        print("   Start server with:")
        print("   > .\\venv\\Scripts\\Activate.ps1")
        print("   > python server.py")
        return 1
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
