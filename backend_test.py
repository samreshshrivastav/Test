import requests
import sys
import json
import time
from datetime import datetime

class CareerMatchAPITester:
    def __init__(self, base_url="https://skill-match-18.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.session = requests.Session()
        self.quiz_questions = []
        self.career_suggestions = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if headers:
            test_headers.update(headers)
            
        if self.session_token:
            test_headers['Authorization'] = f'Bearer {self.session_token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = self.session.get(url, headers=test_headers)
            elif method == 'POST':
                response = self.session.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = self.session.put(url, json=data, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and len(str(response_data)) < 500:
                        print(f"   Response: {response_data}")
                    elif isinstance(response_data, list):
                        print(f"   Response: List with {len(response_data)} items")
                    return success, response_data
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_quiz_questions(self):
        """Test quiz questions endpoint"""
        success, response = self.run_test(
            "Get Quiz Questions",
            "GET",
            "quiz/questions",
            200
        )
        if success and isinstance(response, list):
            self.quiz_questions = response
            print(f"   Found {len(response)} quiz questions")
            if len(response) > 0:
                print(f"   Sample question: {response[0].get('question', 'N/A')}")
                # Verify we have questions from all categories
                categories = set(q.get('category') for q in response)
                print(f"   Categories found: {categories}")
        return success

    def test_auth_me_without_token(self):
        """Test auth/me without authentication"""
        success, response = self.run_test(
            "Get Current User (No Auth)",
            "GET",
            "auth/me",
            401
        )
        return success

    def test_submit_quiz_without_auth(self):
        """Test quiz submission without authentication"""
        sample_responses = {
            "question1": "Option 1",
            "question2": "Option 2"
        }
        success, response = self.run_test(
            "Submit Quiz (No Auth)",
            "POST",
            "quiz/submit",
            401,
            data=sample_responses
        )
        return success

    def test_career_suggestions_without_auth(self):
        """Test career suggestions without authentication"""
        success, response = self.run_test(
            "Get Career Suggestions (No Auth)",
            "GET",
            "career/suggestions",
            401
        )
        return success

    def test_skill_gap_without_auth(self):
        """Test skill gap analysis without authentication"""
        success, response = self.run_test(
            "Get Skill Gap Analysis (No Auth)",
            "GET",
            "career/skill-gap/Software%20Developer",
            401
        )
        return success

    def test_profile_without_auth(self):
        """Test profile endpoint without authentication"""
        success, response = self.run_test(
            "Get Profile (No Auth)",
            "GET",
            "profile",
            401
        )
        return success

    def test_employer_candidates_without_auth(self):
        """Test employer candidates without authentication"""
        success, response = self.run_test(
            "Get Employer Candidates (No Auth)",
            "GET",
            "employer/candidates",
            401
        )
        return success

    def test_auth_session_data_invalid(self):
        """Test auth session data with invalid session ID"""
        success, response = self.run_test(
            "Auth Session Data (Invalid)",
            "GET",
            "auth/session-data",
            400,
            headers={'X-Session-ID': 'invalid-session-id'}
        )
        return success

    def test_logout_without_auth(self):
        """Test logout without authentication"""
        success, response = self.run_test(
            "Logout (No Auth)",
            "POST",
            "auth/logout",
            200
        )
        return success

def main():
    print("🚀 Starting CareerMatch API Testing...")
    print("=" * 60)
    
    tester = CareerMatchAPITester()
    
    # Test public endpoints
    print("\n📋 Testing Public Endpoints...")
    tester.test_quiz_questions()
    
    # Test authentication required endpoints without auth
    print("\n🔒 Testing Protected Endpoints (Without Auth)...")
    tester.test_auth_me_without_token()
    tester.test_submit_quiz_without_auth()
    tester.test_career_suggestions_without_auth()
    tester.test_skill_gap_without_auth()
    tester.test_profile_without_auth()
    tester.test_employer_candidates_without_auth()
    
    # Test auth endpoints
    print("\n🔐 Testing Auth Endpoints...")
    tester.test_auth_session_data_invalid()
    tester.test_logout_without_auth()
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed! Backend APIs are working correctly.")
        return 0
    else:
        failed_tests = tester.tests_run - tester.tests_passed
        print(f"⚠️  {failed_tests} test(s) failed. Check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())