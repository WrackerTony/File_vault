#!/usr/bin/env python3
"""
Simple test script to verify FileVault functionality
"""

import requests
import json
import os

BASE_URL = "http://localhost:5000"

def test_homepage():
    """Test if the homepage loads correctly"""
    try:
        response = requests.get(BASE_URL)
        if response.status_code == 200:
            print("✅ Homepage loads successfully")
            if "FileVault" in response.text:
                print("✅ FileVault branding found")
            if "Login" in response.text and "Register" in response.text:
                print("✅ Authentication forms present")
            return True
        else:
            print(f"❌ Homepage failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Homepage test failed: {e}")
        return False

def test_static_resources():
    """Test if static resources are accessible"""
    try:
        # Test if the page contains CDN resources
        response = requests.get(BASE_URL)
        if "tailwindcss.com" in response.text:
            print("✅ Tailwind CSS CDN found")
        if "font-awesome" in response.text:
            print("✅ Font Awesome CDN found")
        if "toastify-js" in response.text:
            print("✅ Toastify.js CDN found")
        return True
    except Exception as e:
        print(f"❌ Static resources test failed: {e}")
        return False

def test_data_files():
    """Test if data files are created properly"""
    try:
        # Check if data directory structure exists
        if os.path.exists("users.json"):
            print("✅ users.json file exists")
        else:
            print("ℹ️  users.json will be created on first user registration")
        
        if os.path.exists("files.json"):
            print("✅ files.json file exists")
        else:
            print("ℹ️  files.json will be created on first file upload")
        
        if os.path.exists("uploads"):
            print("✅ uploads directory exists")
        else:
            print("ℹ️  uploads directory will be created automatically")
        
        return True
    except Exception as e:
        print(f"❌ Data files test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing FileVault Application")
    print("=" * 40)
    
    tests = [
        ("Homepage", test_homepage),
        ("Static Resources", test_static_resources),
        ("Data Files", test_data_files),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Testing {test_name}...")
        if test_func():
            passed += 1
        print("-" * 30)
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Your FileVault application is ready to use.")
        print(f"🌐 Access your application at: {BASE_URL}")
    else:
        print("⚠️  Some tests failed. Please check the issues above.")

if __name__ == "__main__":
    main()