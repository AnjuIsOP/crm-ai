import json
import requests

with open("../data/email-data-advanced.json", "r") as f:
    emails = json.load(f)

success = 0
duplicate = 0
failed = 0

for email in emails:
    payload = {
        "message_id": email["message_id"],
        "sender": email["sender"],
        "subject": email.get("subject", ""),
        "body": email.get("body", ""),
        "timestamp": email.get("timestamp"),
        "thread_id": email.get("thread_id")
    }

    response = requests.post("http://127.0.0.1:8000/api/ingest", json=payload)
    result = response.json()

    if result.get("status") == "ingested":
        success += 1
        print(f"✓ Ingested: {email['message_id']} | Filter: {result['filter_result']['type']}")
    elif result.get("status") == "duplicate":
        duplicate += 1
        print(f"⚠ Duplicate: {email['message_id']}")
    else:
        failed += 1
        print(f"✗ Failed: {email['message_id']} | {result}")

print(f"\n--- Done ---")
print(f"✓ Ingested: {success}")
print(f"⚠ Duplicates: {duplicate}")
print(f"✗ Failed: {failed}")