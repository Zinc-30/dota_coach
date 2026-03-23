#!/bin/bash
# S05 Recognition API - curl examples

API_BASE="http://localhost:8000/api/v1"

echo "=========================================="
echo "S05 Recognition API - curl Examples"
echo "=========================================="
echo ""

# Create a minimal test image in base64
TEST_IMAGE_B64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

echo "Test 1: Successful Recognition Request"
echo "----------------------------------------"
echo ""
echo "Command:"
echo "curl -X POST ${API_BASE}/recognition/screenshot \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d '{"
echo "    \"image_base64\": \"${TEST_IMAGE_B64}\","
echo "    \"match_mode\": \"ability_draft\","
echo "    \"patch_version\": \"7.36\""
echo "  }'"
echo ""

curl -X POST "${API_BASE}/recognition/screenshot" \
  -H 'Content-Type: application/json' \
  -d "{
    \"image_base64\": \"${TEST_IMAGE_B64}\",
    \"match_mode\": \"ability_draft\",
    \"patch_version\": \"7.36\"
  }" | jq '.' 2>/dev/null || echo "Failed to connect to API"

echo ""
echo ""
echo "Test 2: Invalid Base64"
echo "----------------------"
echo ""

curl -X POST "${API_BASE}/recognition/screenshot" \
  -H 'Content-Type: application/json' \
  -d '{
    "image_base64": "invalid_base64!!!",
    "match_mode": "ability_draft"
  }' | jq '.' 2>/dev/null || echo "Failed to connect to API"

echo ""
echo ""
echo "Test 3: Entity Search"
echo "---------------------"
echo ""
echo "Command:"
echo "curl '${API_BASE}/entities/search?q=anti&limit=5'"
echo ""

curl "${API_BASE}/entities/search?q=anti&limit=5" | jq '.' 2>/dev/null || echo "Failed to connect to API"

echo ""
echo "Done!"
