#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for ProTrade Terminal
Tests all backend endpoints for functionality, authentication, and data integrity.
"""

import requests
import sys
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple

class ProTradeAPITester:
    def __init__(self, base_url: str = "https://bot-trading-platform-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_data = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
        # Test user data
        self.test_email = f"test.user.{int(datetime.now().timestamp())}@example.com"
        self.test_password = "TestPass123!"
        self.test_name = "Test User"

    def log_result(self, test_name: str, passed: bool, details: str = "", expected: str = "", actual: str = ""):
        """Log test result"""
        self.tests_run += 1
        if passed:
            self.tests_passed += 1
            print(f"✅ {test_name} - PASSED")
        else:
            print(f"❌ {test_name} - FAILED: {details}")
            if expected:
                print(f"   Expected: {expected}")
            if actual:
                print(f"   Actual: {actual}")
        
        self.test_results.append({
            "test": test_name,
            "passed": passed,
            "details": details,
            "expected": expected,
            "actual": actual
        })

    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    expected_status: int = 200, headers: Optional[Dict] = None) -> Tuple[bool, Optional[Dict], int]:
        """Make HTTP request and return (success, response_data, status_code)"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        
        request_headers = {'Content-Type': 'application/json'}
        if headers:
            request_headers.update(headers)
        
        # Add auth if available
        if self.session_token:
            request_headers['Authorization'] = f'Bearer {self.session_token}'

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=request_headers, timeout=10)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=request_headers, timeout=10)
            elif method.upper() == 'PATCH':
                response = requests.patch(url, json=data, headers=request_headers, timeout=10)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=request_headers, timeout=10)
            else:
                return False, None, 0

            success = response.status_code == expected_status
            response_data = None
            
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}
                
            return success, response_data, response.status_code
            
        except requests.RequestException as e:
            return False, {"error": str(e)}, 0

    def test_public_endpoints(self):
        """Test endpoints that don't require authentication"""
        print("\n🌐 Testing Public Endpoints...")
        
        # Test supported exchanges
        success, data, status = self.make_request('GET', '/exchanges')
        self.log_result(
            "GET /exchanges", 
            success and data and 'exchanges' in data,
            f"Status: {status}, Response: {data}"
        )
        
        # Test market news (should work without auth)
        success, data, status = self.make_request('GET', '/market/news?limit=5')
        self.log_result(
            "GET /market/news", 
            success and data and 'news' in data,
            f"Status: {status}, Response: {data}"
        )
        
        # Test market trending (should work without auth)
        success, data, status = self.make_request('GET', '/market/trending')
        self.log_result(
            "GET /market/trending", 
            success and data and 'coins' in data,
            f"Status: {status}, Response: {data}"
        )

    def test_authentication(self):
        """Test user registration and login"""
        print("\n🔐 Testing Authentication...")
        
        # Test user registration
        registration_data = {
            "email": self.test_email,
            "password": self.test_password,
            "name": self.test_name
        }
        
        success, data, status = self.make_request('POST', '/auth/register', registration_data)
        if success and data:
            self.session_token = data.get('session_token')
            self.user_data = data.get('user', {})
            
        self.log_result(
            "POST /auth/register", 
            success and self.session_token is not None,
            f"Status: {status}, Got session token: {bool(self.session_token)}"
        )
        
        # Clear session for login test
        original_token = self.session_token
        self.session_token = None
        
        # Test user login
        login_data = {
            "email": self.test_email,
            "password": self.test_password
        }
        
        success, data, status = self.make_request('POST', '/auth/login', login_data)
        if success and data:
            self.session_token = data.get('session_token')
            self.user_data = data.get('user', {})
            
        self.log_result(
            "POST /auth/login", 
            success and self.session_token is not None,
            f"Status: {status}, Got session token: {bool(self.session_token)}"
        )
        
        # Test get current user
        success, data, status = self.make_request('GET', '/auth/me')
        self.log_result(
            "GET /auth/me", 
            success and data and data.get('email') == self.test_email,
            f"Status: {status}, User data: {data}"
        )

    def test_protected_endpoints_without_auth(self):
        """Test that protected endpoints require authentication"""
        print("\n🔒 Testing Protected Endpoints (Without Auth)...")
        
        # Temporarily clear auth
        original_token = self.session_token
        self.session_token = None
        
        endpoints_to_test = [
            '/dashboard/stats',
            '/bots',
            '/exchanges/keys',
            '/trades'
        ]
        
        for endpoint in endpoints_to_test:
            success, data, status = self.make_request('GET', endpoint, expected_status=401)
            self.log_result(
                f"GET {endpoint} (no auth)", 
                status == 401,
                f"Status: {status} (should be 401)"
            )
        
        # Restore auth
        self.session_token = original_token

    def test_dashboard_stats(self):
        """Test dashboard statistics endpoint"""
        print("\n📊 Testing Dashboard Stats...")
        
        success, data, status = self.make_request('GET', '/dashboard/stats')
        
        expected_keys = ['total_bots', 'active_bots', 'connected_exchanges', 'total_trades', 'total_profit_usd']
        has_all_keys = all(key in data for key in expected_keys) if data else False
        
        self.log_result(
            "GET /dashboard/stats", 
            success and has_all_keys,
            f"Status: {status}, Has all keys: {has_all_keys}, Data: {data}"
        )

    def test_bot_management(self):
        """Test bot creation, listing, and management"""
        print("\n🤖 Testing Bot Management...")
        
        # Get current bots
        success, data, status = self.make_request('GET', '/bots')
        self.log_result(
            "GET /bots", 
            success and data and 'bots' in data,
            f"Status: {status}, Bots: {len(data.get('bots', []))}"
        )
        
        # Try to create bot without exchange (should fail)
        bot_data = {
            "name": "Test Bot",
            "exchange_id": "binance",
            "market_type": "spot",
            "symbol": "BTC/USDT",
            "leverage": 1,
            "strategy_params": {}
        }
        
        success, data, status = self.make_request('POST', '/bots', bot_data, expected_status=400)
        self.log_result(
            "POST /bots (no exchange connected)", 
            status == 400,
            f"Status: {status} (should be 400 - exchange not connected)"
        )

    def test_exchange_management(self):
        """Test exchange API key management"""
        print("\n🔄 Testing Exchange Management...")
        
        # Get current exchange keys
        success, data, status = self.make_request('GET', '/exchanges/keys')
        self.log_result(
            "GET /exchanges/keys", 
            success and data and 'keys' in data,
            f"Status: {status}, Keys: {len(data.get('keys', []))}"
        )
        
        # Try to add exchange with fake credentials (should fail but endpoint should work)
        exchange_data = {
            "exchange_id": "binance",
            "api_key": "fake_api_key",
            "api_secret": "fake_api_secret",
            "testnet": True
        }
        
        success, data, status = self.make_request('POST', '/exchanges/keys', exchange_data, expected_status=400)
        self.log_result(
            "POST /exchanges/keys (fake credentials)", 
            status == 400,
            f"Status: {status} (should be 400 - invalid credentials)"
        )

    def test_trade_endpoints(self):
        """Test trading-related endpoints"""
        print("\n💱 Testing Trade Endpoints...")
        
        # Get trades
        success, data, status = self.make_request('GET', '/trades')
        self.log_result(
            "GET /trades", 
            success and data and 'trades' in data,
            f"Status: {status}, Trades: {len(data.get('trades', []))}"
        )
        
        # Get trade stats
        success, data, status = self.make_request('GET', '/trades/stats')
        expected_keys = ['total_trades', 'total_profit_usd', 'win_rate', 'winning_trades', 'losing_trades']
        has_all_keys = all(key in data for key in expected_keys) if data else False
        
        self.log_result(
            "GET /trades/stats", 
            success and has_all_keys,
            f"Status: {status}, Has all keys: {has_all_keys}"
        )

    def test_arbitrage_endpoints(self):
        """Test arbitrage endpoints"""
        print("\n⚖️ Testing Arbitrage Endpoints...")
        
        success, data, status = self.make_request('GET', '/arbitrage/opportunities')
        self.log_result(
            "GET /arbitrage/opportunities", 
            success and data and 'opportunities' in data,
            f"Status: {status}, Opportunities: {len(data.get('opportunities', []))}"
        )

    def test_kyc_endpoints(self):
        """Test KYC endpoints"""
        print("\n🆔 Testing KYC Endpoints...")
        
        # Get KYC status
        success, data, status = self.make_request('GET', '/kyc/status')
        self.log_result(
            "GET /kyc/status", 
            success and data and 'kyc_status' in data,
            f"Status: {status}, KYC Status: {data.get('kyc_status') if data else 'None'}"
        )

    def run_comprehensive_test(self):
        """Run all tests"""
        print("🚀 Starting ProTrade Terminal Backend API Tests")
        print(f"🔗 Testing against: {self.base_url}")
        print("=" * 60)
        
        try:
            # Test public endpoints first
            self.test_public_endpoints()
            
            # Test authentication
            self.test_authentication()
            
            # Test protected endpoints without auth
            self.test_protected_endpoints_without_auth()
            
            # Test with authentication
            if self.session_token:
                self.test_dashboard_stats()
                self.test_bot_management()
                self.test_exchange_management()
                self.test_trade_endpoints()
                self.test_arbitrage_endpoints()
                self.test_kyc_endpoints()
            else:
                print("⚠️  Authentication failed, skipping authenticated tests")
                
        except Exception as e:
            print(f"❌ Test execution failed: {str(e)}")
            
        # Print summary
        print("\n" + "=" * 60)
        print("📋 TEST SUMMARY")
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        # Show failed tests
        failed_tests = [r for r in self.test_results if not r['passed']]
        if failed_tests:
            print(f"\n❌ Failed Tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"   • {test['test']}: {test['details']}")
        
        return self.tests_passed, self.tests_run, failed_tests

def main():
    """Main test execution"""
    tester = ProTradeAPITester()
    passed, total, failed = tester.run_comprehensive_test()
    
    # Exit with appropriate code
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())