import sys
print("TEST SCRIPT STARTED", file=sys.stderr)
print("TEST SCRIPT STARTED")

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

print("\n=== Testing crawl endpoint ===")
response = client.post(
    "/crawl",
    json={
        "start_url": "https://example.com",
        "max_depth": 1,
        "max_pages": 5
    }
)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.json()}")
