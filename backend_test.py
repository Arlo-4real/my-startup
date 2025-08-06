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
        if token:
            headers['Authorization'] = f'Bearer {token}'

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
        timestamp = datetime.now().strftime('%H%M%S')
        poster_data = {
            "email": f"aida.poster.{timestamp}@test.com",
            "password": "TestPass123!",
            "phone": "+996555123456",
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
        timestamp = datetime.now().strftime('%H%M%S')
        doer_data = {
            "email": f"bektur.doer.{timestamp}@test.com",
            "password": "TestPass123!",
            "phone": "+996555654321",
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
            
        login_params = {
            "email": self.poster_user['email'],
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "Login Job Poster",
            "POST",
            "api/auth/login",
            200,
            params=login_params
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
            params={"token": self.poster_token}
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
            params={"token": self.doer_token}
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
            params={"token": self.doer_token}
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
            params={"token": self.poster_token}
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
            params={"token": self.doer_token}
        )
        
        return success

def main():
    print("🚀 Starting Jumush-ker API Tests")
    print("=" * 50)
    
    tester = JumushKerAPITester()
    
    # Run all tests in sequence
    tests = [
        tester.test_health_check,
        tester.test_get_categories,
        tester.test_register_poster,
        tester.test_register_doer,
        tester.test_login_poster,
        tester.test_create_job,
        tester.test_doer_cannot_create_job,
        tester.test_get_jobs,
        tester.test_get_job_details,
        tester.test_place_bid,
        tester.test_poster_cannot_bid,
        tester.test_duplicate_bid
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            tester.tests_run += 1
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 FINAL RESULTS")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())