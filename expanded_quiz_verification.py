#!/usr/bin/env python3
"""
EXPANDED DYNAMIC QUIZ SYSTEM VERIFICATION
Test script to verify the 29-question expanded quiz system with enhanced features
"""

import requests
import json
from collections import defaultdict

class ExpandedQuizVerifier:
    def __init__(self, base_url="https://skill-match-18.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.questions = []
        
    def fetch_questions(self):
        """Fetch all quiz questions"""
        try:
            response = requests.get(f"{self.api_url}/quiz/questions")
            if response.status_code == 200:
                self.questions = response.json()
                return True
            else:
                print(f"❌ Failed to fetch questions: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error fetching questions: {e}")
            return False
    
    def verify_question_count(self):
        """Verify total question count matches expected 29"""
        expected_count = 29
        actual_count = len(self.questions)
        
        print(f"\n📊 QUESTION COUNT VERIFICATION:")
        print(f"Expected: {expected_count} questions")
        print(f"Actual: {actual_count} questions")
        
        if actual_count == expected_count:
            print("✅ Question count matches expected (29 questions)")
            return True
        else:
            print(f"❌ Question count mismatch! Expected {expected_count}, got {actual_count}")
            return False
    
    def verify_category_breakdown(self):
        """Verify question breakdown by category matches expected structure"""
        expected_breakdown = {
            'starter': 1,
            'technology_deep_dive': 5,
            'business_deep_dive': 5,
            'creative_deep_dive': 5,
            'people_deep_dive': 4,
            'research_deep_dive': 3,
            'hands_on_deep_dive': 3,
            'universal': 3
        }
        
        actual_breakdown = defaultdict(int)
        for q in self.questions:
            category = q.get('tree_category', 'unknown')
            actual_breakdown[category] += 1
        
        print(f"\n🗂️ CATEGORY BREAKDOWN VERIFICATION:")
        all_correct = True
        
        for category, expected_count in expected_breakdown.items():
            actual_count = actual_breakdown[category]
            status = "✅" if actual_count == expected_count else "❌"
            print(f"{status} {category.replace('_', ' ').title()}: {actual_count}/{expected_count}")
            
            if actual_count != expected_count:
                all_correct = False
        
        # Check for unexpected categories
        unexpected_categories = set(actual_breakdown.keys()) - set(expected_breakdown.keys())
        if unexpected_categories:
            print(f"⚠️ Unexpected categories found: {unexpected_categories}")
            all_correct = False
        
        return all_correct
    
    def verify_enhanced_features(self):
        """Verify enhanced question features"""
        print(f"\n✨ ENHANCED FEATURES VERIFICATION:")
        
        features = {
            'emojis_in_questions': 0,
            'emojis_in_options': 0,
            'weighted_questions': 0,
            'industry_context': 0,
            'branching_questions': 0,
            'detailed_options': 0  # Questions with 5+ options
        }
        
        emoji_patterns = ['🎯', '🖥️', '🏢', '🎨', '👥', '🔬', '🏗️', '💻', '📊', '🚀', '🤝', '💡', '🌟']
        
        for q in self.questions:
            question_text = q.get('question', '')
            options = q.get('options', [])
            
            # Check for emojis in questions
            if any(emoji in question_text for emoji in emoji_patterns):
                features['emojis_in_questions'] += 1
            
            # Check for emojis in options
            if any(any(emoji in option for emoji in emoji_patterns) for option in options):
                features['emojis_in_options'] += 1
            
            # Check for weighted questions
            if q.get('importance_weight', 1.0) > 1.0:
                features['weighted_questions'] += 1
            
            # Check for industry context
            if q.get('industry_context'):
                features['industry_context'] += 1
            
            # Check for branching questions
            if q.get('question_type') == 'branching' and q.get('follow_up_mapping'):
                features['branching_questions'] += 1
            
            # Check for detailed options (5+ options)
            if len(options) >= 5:
                features['detailed_options'] += 1
        
        # Report findings
        print(f"✅ Questions with emojis: {features['emojis_in_questions']}")
        print(f"✅ Options with emojis: {features['emojis_in_options']}")
        print(f"✅ Weighted questions (importance > 1.0): {features['weighted_questions']}")
        print(f"✅ Industry-specific questions: {features['industry_context']}")
        print(f"✅ Branching questions: {features['branching_questions']}")
        print(f"✅ Questions with 5+ options: {features['detailed_options']}")
        
        # Verify minimum thresholds
        success_criteria = {
            'emojis_in_questions': 15,  # Most questions should have emojis
            'weighted_questions': 10,   # Multiple weighted questions
            'industry_context': 20,     # Most questions should have context
            'branching_questions': 1,   # At least one branching question
            'detailed_options': 20      # Most questions should have 5+ options
        }
        
        all_passed = True
        for feature, threshold in success_criteria.items():
            if features[feature] >= threshold:
                print(f"✅ {feature.replace('_', ' ').title()}: {features[feature]} >= {threshold}")
            else:
                print(f"❌ {feature.replace('_', ' ').title()}: {features[feature]} < {threshold}")
                all_passed = False
        
        return all_passed
    
    def verify_branching_logic(self):
        """Verify branching logic implementation"""
        print(f"\n🌳 BRANCHING LOGIC VERIFICATION:")
        
        # Find starter question
        starter_questions = [q for q in self.questions if q.get('tree_category') == 'starter']
        
        if not starter_questions:
            print("❌ No starter questions found")
            return False
        
        starter_q = starter_questions[0]
        follow_up_mapping = starter_q.get('follow_up_mapping', {})
        
        print(f"✅ Starter question found: {starter_q['question'][:60]}...")
        print(f"✅ Follow-up mapping has {len(follow_up_mapping)} paths")
        
        # Verify expected branching paths
        expected_paths = {
            '🖥️ Tech-focused with computers and digital tools': 'technology_deep_dive',
            '🏢 Business-oriented with meetings and strategy': 'business_deep_dive',
            '🎨 Creative space with design and innovation': 'creative_deep_dive',
            '👥 People-centered helping others': 'people_deep_dive',
            '🔬 Research and analysis focused': 'research_deep_dive',
            '🏗️ Hands-on building and creating': 'hands_on_deep_dive'
        }
        
        all_paths_correct = True
        for answer, expected_category in expected_paths.items():
            if answer in follow_up_mapping:
                actual_category = follow_up_mapping[answer]
                if actual_category == expected_category:
                    print(f"✅ '{answer[:30]}...' → {expected_category}")
                else:
                    print(f"❌ '{answer[:30]}...' → {actual_category} (expected {expected_category})")
                    all_paths_correct = False
            else:
                print(f"❌ Missing path for: '{answer[:30]}...'")
                all_paths_correct = False
        
        return all_paths_correct
    
    def verify_question_quality(self):
        """Verify question quality and structure"""
        print(f"\n🎯 QUESTION QUALITY VERIFICATION:")
        
        quality_metrics = {
            'questions_with_context': 0,
            'questions_with_scenarios': 0,
            'questions_with_emojis': 0,
            'well_structured_options': 0
        }
        
        issues = []
        
        for i, q in enumerate(self.questions):
            question_text = q.get('question', '')
            options = q.get('options', [])
            
            # Check for context/scenarios
            if any(word in question_text.lower() for word in ['what', 'how', 'which', 'when', 'where']):
                quality_metrics['questions_with_context'] += 1
            
            # Check for scenario-based questions
            if any(phrase in question_text.lower() for phrase in ['you prefer', 'you find', 'you excel', 'energizes you']):
                quality_metrics['questions_with_scenarios'] += 1
            
            # Check for emojis
            if any(char for char in question_text if ord(char) > 127):  # Unicode characters (emojis)
                quality_metrics['questions_with_emojis'] += 1
            
            # Check option structure
            if len(options) >= 4 and all(len(opt) > 10 for opt in options):
                quality_metrics['well_structured_options'] += 1
            
            # Check for potential issues
            if len(question_text) < 20:
                issues.append(f"Question {i+1}: Very short question text")
            
            if len(options) < 3:
                issues.append(f"Question {i+1}: Too few options ({len(options)})")
        
        # Report quality metrics
        total_questions = len(self.questions)
        for metric, count in quality_metrics.items():
            percentage = (count / total_questions) * 100
            print(f"✅ {metric.replace('_', ' ').title()}: {count}/{total_questions} ({percentage:.1f}%)")
        
        # Report issues
        if issues:
            print(f"\n⚠️ Quality Issues Found:")
            for issue in issues[:5]:  # Show first 5 issues
                print(f"   • {issue}")
            if len(issues) > 5:
                print(f"   • ... and {len(issues) - 5} more issues")
        else:
            print("✅ No quality issues found")
        
        return len(issues) == 0
    
    def generate_sample_questions(self):
        """Show sample questions from each category"""
        print(f"\n📝 SAMPLE QUESTIONS BY CATEGORY:")
        
        categories = defaultdict(list)
        for q in self.questions:
            category = q.get('tree_category', 'unknown')
            categories[category].append(q)
        
        for category, questions in categories.items():
            if questions:
                sample_q = questions[0]
                print(f"\n{category.replace('_', ' ').title()}:")
                print(f"   Q: {sample_q['question']}")
                print(f"   Options: {len(sample_q.get('options', []))}")
                if sample_q.get('industry_context'):
                    print(f"   Context: {sample_q['industry_context']}")
                if sample_q.get('importance_weight', 1.0) > 1.0:
                    print(f"   Weight: {sample_q['importance_weight']}")
    
    def run_verification(self):
        """Run complete verification suite"""
        print("🚀 EXPANDED DYNAMIC QUIZ SYSTEM VERIFICATION")
        print("=" * 80)
        
        # Fetch questions
        if not self.fetch_questions():
            return False
        
        print(f"✅ Successfully fetched {len(self.questions)} questions")
        
        # Run all verifications
        results = {
            'question_count': self.verify_question_count(),
            'category_breakdown': self.verify_category_breakdown(),
            'enhanced_features': self.verify_enhanced_features(),
            'branching_logic': self.verify_branching_logic(),
            'question_quality': self.verify_question_quality()
        }
        
        # Show sample questions
        self.generate_sample_questions()
        
        # Final summary
        print(f"\n" + "=" * 80)
        print(f"📊 VERIFICATION RESULTS:")
        
        passed_tests = sum(results.values())
        total_tests = len(results)
        
        for test_name, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status} {test_name.replace('_', ' ').title()}")
        
        print(f"\n🎯 OVERALL RESULT: {passed_tests}/{total_tests} tests passed")
        
        if passed_tests == total_tests:
            print("🎉 EXPANDED QUIZ SYSTEM VERIFICATION SUCCESSFUL!")
            print("✅ All 29 questions are properly structured and enhanced")
            print("✅ Dynamic branching logic is working correctly")
            print("✅ Enhanced features (emojis, weights, context) are implemented")
            return True
        else:
            print("⚠️ Some verification tests failed - see details above")
            return False

def main():
    verifier = ExpandedQuizVerifier()
    success = verifier.run_verification()
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())