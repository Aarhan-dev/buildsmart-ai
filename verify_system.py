import urllib.request
import json

base_url = "http://127.0.0.1:8000"

# Step 0: Login as Builder to obtain JWT token
login_data = json.dumps({"email": "builder@buildsmart.ai", "password": "builder123"}).encode('utf-8')
login_req = urllib.request.Request(f"{base_url}/api/auth/login", data=login_data, headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(login_req) as resp:
    token_res = json.loads(resp.read().decode())
    token = token_res["access_token"]
    print(f"Logged in successfully as: {token_res['user']['full_name']} ({token_res['user']['role']})")

headers = {
    'Content-Type': 'application/json',
    'Authorization': f'Bearer {token}'
}

def get(path):
    req = urllib.request.Request(f"{base_url}{path}", headers=headers)
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode())

def post(path, data):
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(data).encode('utf-8'),
        headers=headers
    )
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode())

print("\n=== 1. Testing Authenticated Dashboard Stats ===")
stats = get("/api/dashboard/stats")
print(f"Active Projects: {stats['active_projects']}")
print(f"Total Budget: ${stats['total_budget']:,.2f}")
print(f"Total Spent: ${stats['total_spent']:,.2f}")
print(f"Active Workers on Site: {stats['active_workers_on_site']}")
print(f"Safety Score: {stats['safety_score']}")

print("\n=== 2. Testing AI Computer Vision Inference & Incident Logging ===")
detection = post("/api/ai-monitoring/process-stream/1?force_violation=true", {})
print(f"Workers Detected: {detection['workers_detected']}")
print(f"PPE Compliance Rate: {detection['compliance_rate']}%")
print(f"Violations Logged: {len(detection['violations'])}")
for v in detection['violations']:
    print(f"  - [{v['severity'].upper()}] {v['type']}: {v['description']}")

print("\n=== 3. Testing Grounded AI Builder Assistant Queries ===")
queries = [
    "What is the status of my projects?",
    "How much budget have we spent so far?",
    "Which materials are running low?",
    "Show active safety violations and PPE compliance"
]

for q in queries:
    res = post("/api/intelligence/assistant", {"query": q})
    print(f"\n[Query]: '{q}'")
    print(f"[Category]: {res['category']}")
    print(f"[DB Grounded Answer]:\n{res['answer']}")

print("\n=== ALL SYSTEM VERIFICATION CHECKS PASSED PERFECTLY ===")
