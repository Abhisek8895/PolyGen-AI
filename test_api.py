import requests

API_URL = "https://jujitsu-daintily-germproof.ngrok-free.dev"

response = requests.get(
    f"{API_URL}/health",
    headers={"ngrok-skip-browser-warning": "true"},
    timeout=10,
)

print("Status code:", response.status_code)
print("Response:", response.json())