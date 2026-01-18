print("OMDb test started...")

import requests
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("OMDB_API_KEY")
print("Loaded API key:", api_key)

url = f"http://www.omdbapi.com/?t=Inception&apikey={api_key}"
print("Request URL:", url)

res = requests.get(url)
print("Status code:", res.status_code)

data = res.json()
print("Response JSON:\n", data)

print("OMDb test finished.")
