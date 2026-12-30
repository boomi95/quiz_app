import os

import requests
from dotenv import load_dotenv

load_dotenv()
API = "http://127.0.0.1:5005/api/questions"
headers = {"X-Api-Key": os.getenv("QUIZ_API_KEY", "")}

question = {
    "topic": "finance",
    "difficulty": "easy",
    "question": "What does IPO stand for?",
    "answer": "Initial Public Offering",
    "wrong_answers": ["Internal Profit Order", "Initial Price Offer", "Indian Public Office"],
}


def show(step, response):
    print()
    print(step)
    print("Status code:", response.status_code)
    print(response.json())


show("1. Add without a key", requests.post(API, json=question, timeout=10))

added = requests.post(API, json=question, headers=headers, timeout=10)
show("2. Add with the key", added)

if added.status_code == 201:
    address = f"{API}/{added.json()['id']}"
    input("Refresh /api/questions in your browser to see it, then press Enter here...")

    question["difficulty"] = "medium"
    show("3. Change it to medium", requests.put(address, json=question, headers=headers, timeout=10))
    show("4. Delete it", requests.delete(address, headers=headers, timeout=10))
    show("5. Look for it again", requests.get(address, timeout=10))