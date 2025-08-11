#!/usr/bin/env python3
"""
Test script to specifically validate improved regex patterns
"""

import sys
import os

# Add the parent directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.intent import classify_intent

def test_regex_patterns():
    """Test the improved regex patterns for intent classification"""
    
    test_cases = [
        # Research vs City conflicts (the main issue)
        ("Research about machine learning", "research"),
        ("Find research papers about AI", "research"),
        ("Tell me about Tokyo", "city_info"),
        ("Information about Paris", "city_info"),
        ("Research Tokyo", "research"),  # Should be research, not city
        ("Find papers about artificial intelligence", "research"),
        ("Search for studies on neural networks", "research"),
        
        # Product patterns
        ("Show all products", "product"),
        ("Find iPhone products", "product"),
        ("Search for laptops", "product"),
        ("Electronics", "product"),
        ("Health products", "product"),
        
        # Product creation
        ("Add product iPhone $999", "product_create"),
        ("Create new Smart Watch", "product_create"),
        
        # Weather
        ("Weather in Tokyo", "weather"),
        ("Temperature in London", "weather"),
        
        # Greetings
        ("Hello", "greet"),
        ("Hi there", "greet"),
        
        # Edge cases that caused issues
        ("find research about Tokyo", "research"),  # Should be research, not city
        ("search for papers about machine learning", "research"),
        ("research machine learning", "research"),
    ]
    
    print("TESTING IMPROVED REGEX PATTERNS")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_input, expected_intent in test_cases:
        result = classify_intent(test_input)
        actual_intent = result.intent
        confidence = result.confidence
        entities = result.entities
        
        status = "✅ PASS" if actual_intent == expected_intent else "❌ FAIL"
        if actual_intent == expected_intent:
            passed += 1
        else:
            failed += 1
            
        print(f"Input: '{test_input}'")
        print(f"Expected: {expected_intent} | Got: {actual_intent} | {status}")
        print(f"Confidence: {confidence:.2f} | Entities: {entities}")
        print("-" * 60)
    
    print(f"\nSUMMARY: {passed} passed, {failed} failed")
    if failed == 0:
        print("🎉 All regex patterns working correctly!")
    else:
        print("⚠️ Some patterns need adjustment")

if __name__ == "__main__":
    test_regex_patterns()
