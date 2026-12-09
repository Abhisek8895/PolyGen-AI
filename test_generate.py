import time
import requests

API_URL = "https://jujitsu-daintily-germproof.ngrok-free.dev"   # no slash at the end

payload = {"prompt": "a wooden chair"}

print("Sending request... this can take 2-5 minutes.")
start = time.time()

response = requests.post(
    f"{API_URL}/generate",
    json=payload,
    headers={"ngrok-skip-browser-warning": "true"},
    timeout=900,
)

print("Status code:", response.status_code)
print("Time taken:", round(time.time() - start), "seconds")

if response.status_code == 200:
    with open("result.glb", "wb") as f:
        f.write(response.content)
    print("Saved result.glb,", round(len(response.content) / 1024, 1), "KB")
else:
    print("Error:", response.text)