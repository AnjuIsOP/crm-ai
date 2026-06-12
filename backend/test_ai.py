import requests

payload = {
    "message_id": "test_ai_001",
    "sender": "karen.w@retail-co.com",
    "subject": "Final Warning Before Public Review",
    "body": "I have now sent 3 emails with zero human response. I am cancelling my subscription today.",
    "thread_id": "test_thread_karen"
}

r = requests.post("http://127.0.0.1:8000/api/ingest", json=payload)
print(r.json())