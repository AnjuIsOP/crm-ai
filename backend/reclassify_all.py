import time
from database import SessionLocal, Email, Thread, Action
from classifier import classify_email

db = SessionLocal()

# Get all pending emails
emails = db.query(Email).filter(Email.category == "Pending").all()
print(f"Found {len(emails)} emails to classify...\n")

success = 0
failed = 0

for email in emails:
    # Get thread history
    thread_emails = db.query(Email).filter(
        Email.thread_id == email.thread_id
    ).order_by(Email.timestamp).all()

    thread_history = [
        {
            "sender": e.sender,
            "subject": e.subject,
            "body": e.body,
            "timestamp": str(e.timestamp)
        }
        for e in thread_emails
    ]

    # Classify
    result = classify_email(
        {
            "sender": email.sender,
            "subject": email.subject,
            "body": email.body
        },
        thread_history
    )

    if result["success"]:
        c = result["classification"]
        email.category = c.get("category", "Other")
        email.urgency = c.get("urgency", "Medium")
        email.sentiment_score = c.get("sentiment_score", 0.0)
        email.confidence = c.get("confidence", 0.0)
        email.requires_human = c.get("requires_human", False)

        # Save suggested reply as action
        suggested_reply = c.get("suggested_reply")
        if suggested_reply:
            action = Action(
                email_id=email.id,
                action_type="Auto-Reply",
                proposed_content=suggested_reply,
                is_approved=False
            )
            db.add(action)

        db.commit()
        success += 1
        print(f"✓ {email.message_id} | {email.category} | {email.urgency} | sentiment: {email.sentiment_score}")
    else:
        failed += 1
        print(f"✗ {email.message_id} | Error: {result['error']}")

    # Rate limit pause - 1 request per second
    time.sleep(1)

print(f"\n--- Done ---")
print(f"✓ Classified: {success}")
print(f"✗ Failed: {failed}")

db.close()