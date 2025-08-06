#!/usr/bin/env python3
"""
Focused SMS Verification Test for Jumush-ker
Tests the core SMS functionality with unique data
"""

import requests
import sys
import time
import random
from datetime import datetime

class SMSFocusedTester:
    def __init__(self, base_url="https://b7a27b4d-7b14-4b4d-a161-1c6486b5aa41.preview.emergentagent.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.results = []
        
    def log_result(self, test_name, success, details=""):
        result = {"test": test_name, "success": success, "details": details}
        self.results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    {details}")
        print()

    def test_sms_verification_flow(self):
        """Test complete SMS verification flow"""
        print("🔍 Testing Complete SMS Verification Flow")
        
        # Use a unique phone number
        timestamp = str(int(time.time()))[-6:]  # Last 6 digits of timestamp
        test_phone = f"+996990{timestamp}"
        
        print(f"📱 Using test phone: {test_phone}")
        
        # Step 1: Initiate SMS
        try:
            response = self.session.post(
                f"{self.base_url}/api/sms/initiate",
                json={"phone_number": test_phone},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                transaction_id = data.get('transaction_id')
                self.log_result("SMS Initiation", True, f"Transaction ID: {transaction_id}")
                
                # Step 2: Test verification status
                status_response = self.session.get(
                    f"{self.base_url}/api/sms/status/{transaction_id}",
                    timeout=10
                )
                
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    self.log_result("SMS Status Check", True, f"Status: {status_data.get('status')}")
                else:
                    self.log_result("SMS Status Check", False, f"Status: {status_response.status_code}")
                
                # Step 3: Test invalid verification code
                verify_response = self.session.post(
                    f"{self.base_url}/api/sms/verify",
                    json={
                        "phone_number": test_phone,
                        "verification_code": "000000"
                    },
                    timeout=10
                )
                
                if verify_response.status_code == 200:
                    verify_data = verify_response.json()
                    if verify_data.get('success') == False:
                        self.log_result("Invalid Code Rejection", True, "Invalid code properly rejected")
                    else:
                        self.log_result("Invalid Code Rejection", False, "Invalid code was accepted")
                else:
                    self.log_result("Invalid Code Rejection", False, f"Status: {verify_response.status_code}")
                    
            else:
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
                self.log_result("SMS Initiation", False, f"Status: {response.status_code}, Error: {error_data}")
                
        except Exception as e:
            self.log_result("SMS Verification Flow", False, f"Exception: {str(e)}")

    def test_phone_validation(self):
        """Test phone number validation"""
        print("🔍 Testing Phone Number Validation")
        
        test_cases = [
            # Valid Kyrgyz numbers
            ("+996990123456", True, "Beeline valid"),
            ("+996700123456", True, "Megacom valid"),
            ("+996555123456", True, "O! valid"),
            
            # Invalid numbers
            ("+1234567890", False, "US number"),
            ("+7771234567", False, "Kazakhstan number"),
            ("996990123456", False, "Missing +"),
            ("+996123456789", False, "Too many digits"),
        ]
        
        for phone, should_succeed, description in test_cases:
            try:
                response = self.session.post(
                    f"{self.base_url}/api/sms/initiate",
                    json={"phone_number": phone},
                    timeout=10
                )
                
                if should_succeed:
                    success = response.status_code == 200
                    self.log_result(f"Valid Phone ({description})", success, f"Phone: {phone}, Status: {response.status_code}")
                else:
                    success = response.status_code in [400, 422]
                    self.log_result(f"Invalid Phone ({description})", success, f"Phone: {phone}, Status: {response.status_code}")
                    
                time.sleep(0.5)  # Avoid rate limiting
                
            except Exception as e:
                self.log_result(f"Phone Validation ({description})", False, f"Exception: {str(e)}")

    def test_user_registration_with_sms(self):
        """Test user registration with SMS verification requirement"""
        print("🔍 Testing User Registration with SMS Requirements")
        
        timestamp = str(int(time.time()))[-6:]
        test_phone = f"+996555{timestamp}"
        
        user_data = {
            "email": f"test_{timestamp}@example.com",
            "password": "TestPass123!",
            "phone": test_phone,
            "name": f"Test User {timestamp}",
            "user_type": "poster",
            "location": "Bishkek"
        }
        
        try:
            response = self.session.post(
                f"{self.base_url}/api/auth/register",
                json=user_data,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                user = data.get('user', {})
                phone_verified = user.get('phone_verified', False)
                
                self.log_result(
                    "User Registration", 
                    True, 
                    f"User created, phone_verified: {phone_verified}"
                )
                
                # Test that job posting fails without phone verification
                if 'access_token' in data:
                    job_data = {
                        "title": "Test Job",
                        "description": "Test job description",
                        "category": "it",
                        "location": "Bishkek",
                        "budget": 100.0,
                        "budget_type": "fixed"
                    }
                    
                    job_response = self.session.post(
                        f"{self.base_url}/api/jobs",
                        json=job_data,
                        headers={"Authorization": f"Bearer {data['access_token']}"},
                        timeout=10
                    )
                    
                    # Should fail with 403 because phone is not verified
                    success = job_response.status_code == 403
                    self.log_result(
                        "Job Posting Without Phone Verification", 
                        success, 
                        f"Expected 403, got {job_response.status_code}"
                    )
                    
            else:
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
                self.log_result("User Registration", False, f"Status: {response.status_code}, Error: {error_data}")
                
        except Exception as e:
            self.log_result("User Registration with SMS", False, f"Exception: {str(e)}")

    def run_all_tests(self):
        """Run all focused SMS tests"""
        print("🚀 Starting Focused SMS Verification Tests")
        print("=" * 50)
        
        self.test_sms_verification_flow()
        self.test_phone_validation()
        self.test_user_registration_with_sms()
        
        # Summary
        total = len(self.results)
        passed = sum(1 for r in self.results if r['success'])
        
        print("=" * 50)
        print(f"📊 SUMMARY")
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        if passed >= total * 0.8:
            print("🎉 SMS verification system is working well!")
            return True
        else:
            print("⚠️ Some issues found in SMS verification system")
            return False

def main():
    tester = SMSFocusedTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())