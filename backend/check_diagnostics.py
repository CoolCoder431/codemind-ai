import urllib.request
import json

URL = "http://127.0.0.1:8000/repositories/1/analysis"

with urllib.request.urlopen(URL) as response:
    data = json.loads(response.read().decode("utf-8"))

print("\n========== SUMMARY ==========")
print(json.dumps(data.get("summary", {}), indent=4))

print("\n========== DIAGNOSTICS ==========")
print(json.dumps(data.get("diagnostics", {}), indent=4))