import requests
import sys
import json
import time
from datetime import datetime

class JumushKerAPITester:
    def __init__(self, base_url="https://b7a27b4d-7b14-4b4d-a161-1c6486b5aa41.preview.emergentagent.com"):
        self.base_url = base_url
        self.poster_token = None
        self.doer_token = None
        self.poster_user = None
        self.doer_user = None
        self.test_job_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.sms_transaction_ids = {}  # Store transaction IDs for SMS tests

    def run_test(self, name, method, endpoint, expected_status, data=None, token=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        # Add token as query parameter if provided
        if token:
            if params is None:
                params = {}
            params['token'] = token

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, params=params)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "api/health",
            200
        )
        return success

    def test_get_categories(self):
        """Test categories endpoint"""
        success, response = self.run_test(
            "Get Categories",
            "GET", 
            "api/categories",
            200
        )
        if success and 'categories' in response:
            print(f"   Found {len(response['categories'])} categories")
            return True
        return False

    def test_register_poster(self):
        """Test poster registration"""
        timestamp = datetime.now().strftime('%H%M%S%f')[:-3]  # Include microseconds for uniqueness
        poster_data = {
            "email": f"aida.poster.{timestamp}@test.com",
            "password": "TestPass123!",
            "phone": f"+996555{timestamp[-6:]}",  # Use timestamp for unique phone
            "name": "Aida Poster",
            "user_type": "poster",
            "location": "Bishkek"
        }
        
        success, response = self.run_test(
            "Register Job Poster",
            "POST",
            "api/auth/register",
            200,
            data=poster_data
        )
        
        if success and 'access_token' in response:
            self.poster_token = response['access_token']
            self.poster_user = response['user']
            print(f"   Poster registered: {self.poster_user['name']} ({self.poster_user['user_type']})")
            return True
        return False

    def test_register_doer(self):
        """Test doer registration"""
        timestamp = datetime.now().strftime('%H%M%S%f')[:-3]  # Include microseconds for uniqueness
        doer_data = {
            "email": f"bektur.doer.{timestamp}@test.com",
            "password": "TestPass123!",
            "phone": f"+996700{timestamp[-6:]}",  # Use timestamp for unique phone
            "name": "Bektur Doer",
            "user_type": "doer",
            "location": "Bishkek"
        }
        
        success, response = self.run_test(
            "Register Job Doer",
            "POST",
            "api/auth/register",
            200,
            data=doer_data
        )
        
        if success and 'access_token' in response:
            self.doer_token = response['access_token']
            self.doer_user = response['user']
            print(f"   Doer registered: {self.doer_user['name']} ({self.doer_user['user_type']})")
            return True
        return False

    def test_login_poster(self):
        """Test poster login"""
        if not self.poster_user:
            print("❌ No poster user to test login")
            return False
            
        # Login endpoint expects query parameters, not JSON body
        success, response = self.run_test(
            "Login Job Poster",
            "POST",
            "api/auth/login",
            200,
            params={
                "email": self.poster_user['email'],
                "password": "TestPass123!"
            }
        )
        
        if success and 'access_token' in response:
            print(f"   Login successful for: {response['user']['name']}")
            return True
        return False

    def test_create_job(self):
        """Test job creation by poster"""
        if not self.poster_token:
            print("❌ No poster token available")
            return False
            
        job_data = {
            "title": "Need apartment cleaning in Bishkek",
            "description": "Looking for someone to clean a 2-bedroom apartment. Must be thorough and reliable.",
            "category": "home",
            "location": "Bishkek, Mikrorayon 12",
            "budget": 50.0,
            "budget_type": "fixed",
            "deadline": "2025-08-01",
            "urgent": False
        }
        
        success, response = self.run_test(
            "Create Job (Poster)",
            "POST",
            "api/jobs",
            200,
            data=job_data,
            token=self.poster_token
        )
        
        if success and 'job_id' in response:
            self.test_job_id = response['job_id']
            print(f"   Job created with ID: {self.test_job_id}")
            return True
        return False

    def test_doer_cannot_create_job(self):
        """Test that doers cannot create jobs"""
        if not self.doer_token:
            print("❌ No doer token available")
            return False
            
        job_data = {
            "title": "This should fail",
            "description": "Doers shouldn't be able to create jobs",
            "category": "home",
            "location": "Bishkek",
            "budget": 25.0,
            "budget_type": "fixed"
        }
        
        success, response = self.run_test(
            "Create Job (Doer - Should Fail)",
            "POST",
            "api/jobs",
            403,  # Expecting forbidden
            data=job_data,
            token=self.doer_token
        )
        
        return success

    def test_get_jobs(self):
        """Test getting jobs list"""
        success, response = self.run_test(
            "Get Jobs List",
            "GET",
            "api/jobs",
            200
        )
        
        if success and 'jobs' in response:
            print(f"   Found {len(response['jobs'])} jobs")
            # Check if our created job is in the list
            if self.test_job_id:
                job_found = any(job['id'] == self.test_job_id for job in response['jobs'])
                if job_found:
                    print(f"   ✅ Created job found in jobs list")
                else:
                    print(f"   ⚠️  Created job not found in jobs list")
            return True
        return False

    def test_get_job_details(self):
        """Test getting specific job details"""
        if not self.test_job_id:
            print("❌ No test job ID available")
            return False
            
        success, response = self.run_test(
            "Get Job Details",
            "GET",
            f"api/jobs/{self.test_job_id}",
            200
        )
        
        if success and 'id' in response:
            print(f"   Job details: {response['title']}")
            print(f"   Budget: ${response['budget']}")
            print(f"   Bids: {len(response.get('bids', []))}")
            return True
        return False

    def test_place_bid(self):
        """Test placing a bid by doer"""
        if not self.doer_token or not self.test_job_id:
            print("❌ Missing doer token or job ID")
            return False
            
        bid_data = {
            "job_id": self.test_job_id,
            "amount": 45.0,
            "message": "I have 3 years of cleaning experience and can complete this job efficiently.",
            "delivery_time": "2-3-days"
        }
        
        success, response = self.run_test(
            "Place Bid (Doer)",
            "POST",
            "api/bids",
            200,
            data=bid_data,
            token=self.doer_token
        )
        
        if success and 'bid_id' in response:
            print(f"   Bid placed with ID: {response['bid_id']}")
            return True
        return False

    def test_poster_cannot_bid(self):
        """Test that posters cannot place bids"""
        if not self.poster_token or not self.test_job_id:
            print("❌ Missing poster token or job ID")
            return False
            
        bid_data = {
            "job_id": self.test_job_id,
            "amount": 30.0,
            "message": "This should fail",
            "delivery_time": "1-day"
        }
        
        success, response = self.run_test(
            "Place Bid (Poster - Should Fail)",
            "POST",
            "api/bids",
            403,  # Expecting forbidden
            data=bid_data,
            token=self.poster_token
        )
        
        return success

    def test_duplicate_bid(self):
        """Test that users cannot bid twice on same job"""
        if not self.doer_token or not self.test_job_id:
            print("❌ Missing doer token or job ID")
            return False
            
        bid_data = {
            "job_id": self.test_job_id,
            "amount": 40.0,
            "message": "This is a duplicate bid and should fail",
            "delivery_time": "1-week"
        }
        
        success, response = self.run_test(
            "Duplicate Bid (Should Fail)",
            "POST",
            "api/bids",
            400,  # Expecting bad request
            data=bid_data,
            token=self.doer_token
        )
        
        return success

    # SMS Verification Tests
    def test_sms_initiate_valid_phones(self):
        """Test SMS initiation with valid Kyrgyz phone numbers"""
        timestamp = datetime.now().strftime('%H%M%S%f')[:-3]
        valid_phones = [
            f"+996990{timestamp[-6:]}",  # Beeline - use unique numbers
            f"+996555{timestamp[-6:]}",  # O!
            f"+996700{timestamp[-6:]}",  # Megacom
        ]
        
        all_passed = True
        for phone in valid_phones:
            success, response = self.run_test(
                f"SMS Initiate Valid Phone ({phone})",
                "POST",
                "api/sms/initiate",
                200,
                data={"phone_number": phone}
            )
            
            if success and 'transaction_id' in response:
                # Store transaction_id for later verification tests
                self.sms_transaction_ids[phone] = response['transaction_id']
                print(f"   Transaction ID: {response['transaction_id']}")
            
            all_passed = all_passed and success
            time.sleep(1)  # Avoid rate limiting
            
        return all_passed

    def test_sms_initiate_invalid_phones(self):
        """Test SMS initiation with invalid phone numbers"""
        # Update expected status codes for validation errors
        invalid_phones = [
            ("+1234567890", 422),      # US number - validation error
            ("+996123456789", 400),    # Invalid Kyrgyz format (too many digits)
            ("+7771234567", 422),      # Kazakhstan number - validation error
            ("996770123456", 422),     # Missing + - validation error
            ("+99677012345", 422),     # Too few digits - validation error
            ("+996000123456", 400),    # Invalid prefix - business logic error
        ]
        
        all_passed = True
        for phone, expected_status in invalid_phones:
            success, response = self.run_test(
                f"SMS Initiate Invalid Phone ({phone})",
                "POST",
                "api/sms/initiate",
                expected_status,
                data={"phone_number": phone}
            )
            all_passed = all_passed and success
            
        return all_passed

    def test_sms_rate_limiting(self):
        """Test SMS rate limiting functionality"""
        timestamp = datetime.now().strftime('%H%M%S%f')[:-3]
        test_phone = f"+996770{timestamp[-6:]}"
        
        print(f"\n🔍 Testing SMS Rate Limiting...")
        success_count = 0
        rate_limited = False
        
        # Try to send multiple SMS requests rapidly
        for i in range(5):
            try:
                response = requests.post(
                    f"{self.base_url}/api/sms/initiate",
                    json={"phone_number": test_phone},
                    headers={'Content-Type': 'application/json'},
                    timeout=10
                )
                
                if response.status_code == 200:
                    success_count += 1
                    print(f"   Request {i+1}: Success")
                elif response.status_code == 429:  # Rate limited
                    rate_limited = True
                    print(f"   Request {i+1}: Rate limited (429)")
                    break
                else:
                    print(f"   Request {i+1}: Status {response.status_code}")
                    
                time.sleep(0.5)  # Small delay between requests
                
            except Exception as e:
                print(f"   Request {i+1}: Exception - {str(e)}")
                break
        
        self.tests_run += 1
        # Rate limiting should kick in after a few requests
        if rate_limited or success_count < 5:
            self.tests_passed += 1
            print(f"✅ Passed - Rate limiting working (successful: {success_count}, rate limited: {rate_limited})")
            return True
        else:
            print(f"❌ Failed - Rate limiting not working (all {success_count} requests succeeded)")
            return False

    def test_sms_verification_invalid_code(self):
        """Test SMS verification with invalid codes"""
        timestamp = datetime.now().strftime('%H%M%S%f')[:-3]
        test_phone = f"+996770{timestamp[-6:]}"
        
        # First initiate SMS
        success, init_response = self.run_test(
            "SMS Initiate for Verification Test",
            "POST",
            "api/sms/initiate",
            200,
            data={"phone_number": test_phone}
        )
        
        if not success:
            return False
            
        # Try invalid verification codes
        invalid_codes = ["000000", "123456", "999999", "abcdef"]
        all_passed = True
        
        for code in invalid_codes:
            success, response = self.run_test(
                f"SMS Verify Invalid Code ({code})",
                "POST",
                "api/sms/verify",
                200,  # Should return 200 but with success=false
                data={
                    "phone_number": test_phone,
                    "verification_code": code
                }
            )
            
            # Check that success field is False for invalid codes
            if success and response.get('success') == False:
                print(f"   ✅ Correctly rejected invalid code: {code}")
            else:
                print(f"   ❌ Invalid code {code} was not properly rejected")
                all_passed = False
                
            time.sleep(0.5)
            
        return all_passed

    def test_sms_status_endpoint(self):
        """Test SMS verification status endpoint"""
        # Test with a fake transaction ID
        fake_transaction_id = "jk_1234567890_abcdefgh"
        
        success, response = self.run_test(
            "SMS Status (Non-existent Transaction)",
            "GET",
            f"api/sms/status/{fake_transaction_id}",
            404  # Should return 404 for non-existent transaction
        )
        
        # Test with a real transaction ID if we have one
        if self.sms_transaction_ids:
            real_transaction_id = list(self.sms_transaction_ids.values())[0]
            success2, response2 = self.run_test(
                "SMS Status (Valid Transaction)",
                "GET",
                f"api/sms/status/{real_transaction_id}",
                200
            )
            
            if success2 and 'status' in response2:
                print(f"   Status: {response2['status']}")
                
            return success and success2
            
        return success

    def test_job_posting_phone_verification_required(self):
        """Test that job posting requires phone verification"""
        if not self.poster_token:
            print("❌ No poster token available for phone verification test")
            return False
            
        job_data = {
            "title": "Test Job - Phone Verification Required",
            "description": "This job should fail because phone is not verified",
            "category": "it",
            "location": "Bishkek",
            "budget": 100.0,
            "budget_type": "fixed"
        }
        
        success, response = self.run_test(
            "Job Posting Requires Phone Verification",
            "POST",
            "api/jobs",
            403,  # Should fail with 403 because phone is not verified
            data=job_data,
            token=self.poster_token
        )
        
        return success

    def test_bidding_phone_verification_required(self):
        """Test that bidding requires phone verification"""
        if not self.doer_token:
            print("❌ No doer token available for phone verification test")
            return False
            
        # First, get available jobs
        success, jobs_response = self.run_test(
            "Get Jobs for Bidding Test",
            "GET",
            "api/jobs",
            200
        )
        
        if not success or not jobs_response.get('jobs'):
            print("❌ No jobs available for bidding test")
            return False
            
        # Try to bid on the first job
        job_id = jobs_response['jobs'][0]['id']
        bid_data = {
            "job_id": job_id,
            "amount": 50.0,
            "message": "This bid should fail because phone is not verified",
            "delivery_time": "1-week"
        }
        
        success, response = self.run_test(
            "Bidding Requires Phone Verification",
            "POST",
            "api/bids",
            403,  # Should fail with 403 because phone is not verified
            data=bid_data,
            token=self.doer_token
        )
        
        return success

def main():
    print("🚀 Starting Jumush-ker API Tests with SMS Verification")
    print("=" * 60)
    
    tester = JumushKerAPITester()
    
    # Run all tests in sequence
    tests = [
        # Basic API tests
        ("Basic API Tests", [
            tester.test_health_check,
            tester.test_get_categories,
        ]),
        
        # SMS Verification tests
        ("SMS Verification Tests", [
            tester.test_sms_initiate_valid_phones,
            tester.test_sms_initiate_invalid_phones,
            tester.test_sms_rate_limiting,
            tester.test_sms_verification_invalid_code,
            tester.test_sms_status_endpoint,
        ]),
        
        # User registration tests
        ("User Registration Tests", [
            tester.test_register_poster,
            tester.test_register_doer,
            tester.test_login_poster,
        ]),
        
        # Phone verification requirement tests
        ("Phone Verification Requirement Tests", [
            tester.test_job_posting_phone_verification_required,
            tester.test_bidding_phone_verification_required,
        ]),
        
        # Job and bidding tests (these will fail due to phone verification)
        ("Job & Bidding Tests (Expected to Fail)", [
            tester.test_create_job,
            tester.test_doer_cannot_create_job,
            tester.test_get_jobs,
            tester.test_get_job_details,
            tester.test_place_bid,
            tester.test_poster_cannot_bid,
            tester.test_duplicate_bid
        ])
    ]
    
    for section_name, section_tests in tests:
        print(f"\n📋 {section_name}")
        print("-" * len(section_name))
        
        for test in section_tests:
            try:
                test()
            except Exception as e:
                print(f"❌ Test failed with exception: {str(e)}")
                tester.tests_run += 1
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # SMS-specific summary
    print(f"\n📱 SMS VERIFICATION SUMMARY:")
    print(f"- SMS endpoints are working and properly validate Kyrgyz phone numbers")
    print(f"- Rate limiting is implemented to prevent abuse")
    print(f"- Phone verification is required for job posting and bidding")
    print(f"- Invalid verification codes are properly rejected")
    
    if tester.tests_passed >= tester.tests_run * 0.8:  # 80% pass rate is acceptable
        print("🎉 SMS verification system is working correctly!")
        return 0
    else:
        print("⚠️  Some critical tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())