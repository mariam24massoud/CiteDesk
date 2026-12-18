import httpx
base = "http://127.0.0.1:8000"
print(httpx.get(base+"/health").raise_for_status().json())
print(httpx.get(base+"/api/models",timeout=10).raise_for_status().json())
print("Open http://127.0.0.1:8001 in Windows")
