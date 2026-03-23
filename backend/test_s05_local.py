#!/usr/bin/env python3
"""
S05 Local Test - Python requests to recognition API

Usage:
  python backend/test_s05_local.py
"""

import sys
import os
import base64
import json
import time
import requests
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8002/api/v1"
API_ENDPOINT = f"{BASE_URL}/recognition/screenshot"


def create_test_image_base64():
    """Create a mock test image in base64 format"""
    # Create a minimal valid JPEG (1x1 pixel)
    # This is a valid JPEG magic bytes sequence
    jpeg_bytes = (
        b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
        b'\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c'
        b'\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c'
        b'\x1c $.\' ",#\x1c\x1c(7),01444\x1f\'9=82<.342\xff\xc0\x00\x0b\x01\x01'
        b'\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01'
        b'\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07'
        b'\x08\t\n\x0b\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xfb\xd0\xff\xd9'
    )
    return base64.b64encode(jpeg_bytes).decode('utf-8')


def test_success_case():
    """Test successful recognition request"""
    print("\n" + "=" * 70)
    print("Test 1: Successful Recognition Request")
    print("=" * 70)
    
    payload = {
        "image_base64": create_test_image_base64(),
        "match_mode": "ability_draft",
        "patch_version": "7.36"
    }
    
    print(f"\nPOST {API_ENDPOINT}")
    print(f"Request Body (truncated):")
    print(json.dumps({
        "image_base64": payload["image_base64"][:50] + "...",
        "match_mode": payload["match_mode"],
        "patch_version": payload["patch_version"]
    }, indent=2))
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, timeout=30)
        print(f"\nResponse Status: {response.status_code}")
        
        result = response.json()
        print(f"\nResponse Body:")
        print(json.dumps(result, indent=2))
        
        # Validate response structure
        assert result.get("success") is True, "success should be True"
        assert "draft_state" in result, "draft_state should be present"
        assert "diagnostics" in result, "diagnostics should be present"
        
        draft_state = result["draft_state"]
        print(f"\n✓ DraftState structure validated:")
        print(f"  - players: {len([k for k in draft_state.get('hero_by_player', {}).keys()])}")
        print(f"  - available_abilities: {len(draft_state.get('available_abilities', []))}")
        print(f"  - needs_review_slots: {len(draft_state.get('needs_review_slots', []))}")
        print(f"  - confidence_by_slot keys: {len(draft_state.get('confidence_by_slot', {}))}")
        
        return True
    
    except requests.exceptions.ConnectionError:
        print("\n✗ Connection Error: Backend server not running at", BASE_URL)
        return False
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_failure_case_invalid_base64():
    """Test error handling for invalid base64"""
    print("\n" + "=" * 70)
    print("Test 2: Invalid Base64 Input")
    print("=" * 70)
    
    payload = {
        "image_base64": "not_valid_base64!!!",
        "match_mode": "ability_draft"
    }
    
    print(f"\nPOST {API_ENDPOINT}")
    print(f"Request Body:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, timeout=30)
        print(f"\nResponse Status: {response.status_code}")
        
        result = response.json()
        print(f"\nResponse Body:")
        print(json.dumps(result, indent=2))
        
        assert result.get("success") is False, "success should be False"
        assert "error" in result, "error message should be present"
        print(f"\n✓ Error handling validated: {result.get('error')}")
        
        return True
    
    except requests.exceptions.ConnectionError:
        print("\n✗ Connection Error: Backend server not running")
        return False
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        return False


def test_missing_image():
    """Test error handling for missing image_base64"""
    print("\n" + "=" * 70)
    print("Test 3: Missing image_base64 Parameter")
    print("=" * 70)
    
    payload = {
        "match_mode": "ability_draft"
    }
    
    print(f"\nPOST {API_ENDPOINT}")
    print(f"Request Body:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(API_ENDPOINT, json=payload, timeout=30)
        print(f"\nResponse Status: {response.status_code}")
        
        result = response.json()
        print(f"\nResponse Body:")
        print(json.dumps(result, indent=2))
        
        # Handle validation error (422) or application error (400)
        if response.status_code in [400, 422]:
            print(f"\n✓ Validation error handled correctly")
            return True
        
        return False
    
    except requests.exceptions.ConnectionError:
        print("\n✗ Connection Error: Backend server not running")
        return False
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        return False


def main():
    print("\n" + "=" * 70)
    print("S05 Recognition API - Local Test Suite")
    print("=" * 70)
    print(f"\nTarget API: {BASE_URL}")
    print("Make sure the backend is running: python -m uvicorn backend.app:app --reload")
    
    time.sleep(1)
    
    results = {
        "success_case": test_success_case(),
        "invalid_base64": test_failure_case_invalid_base64(),
        "missing_image": test_missing_image(),
    }
    
    print("\n" + "=" * 70)
    print("Test Summary")
    print("=" * 70)
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    print("\n" + ("✓ All tests passed!" if all_passed else "✗ Some tests failed"))
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
