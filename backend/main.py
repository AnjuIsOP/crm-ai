from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import get_db, Email, Thread, Contact, Action, AuditLog
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from classifier import classify_email

app = FastAPI(title="CRM AI System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="../frontend"), name="static")

@app.get("/ui")
def serve_ui():
    return FileResponse("../frontend/index.html")

class EmailPayload(BaseModel):
    message_id: str
    sender: str
    subject: Optional[str] = ""
    body: Optional[str] = ""
    timestamp: Optional[str] = None
    thread_id: Optional[str] = None

def heuristic_filter(email: EmailPayload):
    spam_keywords = ["SEO", "front page of Google", "Nigerian prince", "inheritance",
                     "click here to claim", "collab opportunity", "quick question for the right person"]
    urgency_keywords = ["URGENT", "P0", "legal", "cease and desist", "ransomware",
                        "BTC", "exfiltrated", "dark web"]
    security_keywords = ["suspicious login", "ransomware", "exfiltrated", "data breach", "BTC"]
    internal_domains = ["@internal.com", "@mycompany.com"]

    body_lower = (email.body or "").lower()
    subject_lower = (email.subject or "").lower()
    combined = body_lower + " " + subject_lower

    for domain in internal_domains:
        if domain in email.sender:
            return {"type": "internal", "priority": 1}

    for keyword in spam_keywords:
        if keyword.lower() in combined:
            return {"type": "spam", "priority": 0}

    for keyword in security_keywords:
        if keyword.lower() in combined:
            return {"type": "security", "priority": 100}

    for keyword in urgency_keywords:
        if keyword.lower() in combined:
            return {"type": "urgent", "priority": 90}

    return {"type": "normal", "priority": 50}

@app.post("/api/ingest")
def ingest_email(payload: EmailPayload, db: Session = Depends(get_db)):
    if not payload.body or not payload.body.strip():
        raise HTTPException(status_code=400, detail={
            "error_code": "EMPTY_BODY",
            "message": "Email body cannot be empty",
            "details": "Provide a non-whitespace body"
        })

    existing = db.query(Email).filter(Email.message_id == payload.message_id).first()
    if existing:
        return {"status": "duplicate", "message": "Email already ingested", "message_id": payload.message_id}

    body = payload.body
    if len(body) > 10000:
        body = body[:10000] + "... [truncated]"

    filter_result = heuristic_filter(payload)

    thread = db.query(Thread).filter(Thread.thread_id == payload.thread_id).first()
    if not thread:
        thread = Thread(
            thread_id=payload.thread_id or payload.message_id,
            subject=payload.subject,
            sender_email=payload.sender,
            first_seen_at=datetime.utcnow(),
            last_updated_at=datetime.utcnow(),
            status="Open"
        )
        db.add(thread)
        db.flush()
    else:
        thread.last_updated_at = datetime.utcnow()

    try:
        ts = datetime.fromisoformat(payload.timestamp.replace("Z", "+00:00")) if payload.timestamp else datetime.utcnow()
    except:
        ts = datetime.utcnow()

    ai_category = filter_result["type"] if filter_result["type"] in ["spam", "internal"] else "Pending"
    ai_urgency = "Critical" if filter_result["type"] == "security" else "Medium"
    ai_sentiment = None
    ai_confidence = None
    ai_requires_human = False
    suggested_reply = None

    if filter_result["type"] not in ["spam", "internal"]:
        thread_emails = db.query(Email).filter(Email.thread_id == thread.id).order_by(Email.timestamp).all()
        thread_history = [
            {"sender": e.sender, "subject": e.subject, "body": e.body, "timestamp": str(e.timestamp)}
            for e in thread_emails
        ]
        thread_history.append({"sender": payload.sender, "subject": payload.subject, "body": body, "timestamp": str(ts)})

        ai_result = classify_email(
            {"sender": payload.sender, "subject": payload.subject, "body": body},
            thread_history
        )

        if ai_result["success"]:
            c = ai_result["classification"]
            ai_category = c.get("category", "Other")
            ai_urgency = c.get("urgency", "Medium")
            ai_sentiment = c.get("sentiment_score", 0.0)
            ai_confidence = c.get("confidence", 0.0)
            ai_requires_human = c.get("requires_human", False)
            suggested_reply = c.get("suggested_reply")

    email = Email(
        thread_id=thread.id,
        message_id=payload.message_id,
        sender=payload.sender,
        subject=payload.subject,
        body=body,
        timestamp=ts,
        status="Received",
        category=ai_category,
        urgency=ai_urgency,
        sentiment_score=ai_sentiment,
        confidence=ai_confidence,
        requires_human=ai_requires_human
    )
    db.add(email)
    db.flush()

    if suggested_reply:
        action = Action(
            email_id=email.id,
            action_type="Auto-Reply",
            proposed_content=suggested_reply,
            is_approved=False
        )
        db.add(action)

    contact = db.query(Contact).filter(Contact.email == payload.sender).first()
    if not contact:
        contact = Contact(email=payload.sender, last_contact_at=datetime.utcnow())
        db.add(contact)
    else:
        contact.last_contact_at = datetime.utcnow()

    db.commit()

    return {
        "status": "ingested",
        "message_id": payload.message_id,
        "filter_result": filter_result,
        "thread_id": thread.thread_id
    }

@app.get("/dashboard/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(Email).count()
    spam = db.query(Email).filter(Email.category == "spam").count()
    escalated = db.query(Email).filter(Email.status == "Escalated").count()
    needs_human = db.query(Email).filter(Email.requires_human == True).count()
    critical = db.query(Email).filter(Email.urgency == "Critical").count()
    return {
        "total": total,
        "spam_filtered": spam,
        "escalated": escalated,
        "needs_human": needs_human,
        "critical": critical
    }

@app.get("/threads/{contact_email}")
def get_thread(contact_email: str, db: Session = Depends(get_db)):
    emails = db.query(Email).filter(Email.sender == contact_email).order_by(Email.timestamp).all()
    if not emails:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "No emails found for this contact",
            "details": contact_email
        })
    return [
        {
            "message_id": e.message_id,
            "subject": e.subject,
            "body": e.body,
            "timestamp": str(e.timestamp),
            "category": e.category,
            "urgency": e.urgency,
            "status": e.status,
            "sentiment_score": e.sentiment_score
        } for e in emails
    ]

@app.get("/contacts/{email}")
def get_contact(email: str, db: Session = Depends(get_db)):
    contact = db.query(Contact).filter(Contact.email == email).first()
    if not contact:
        raise HTTPException(status_code=404, detail={
            "error_code": "NOT_FOUND",
            "message": "Contact not found",
            "details": email
        })
    return {
        "email": contact.email,
        "name": contact.name,
        "company": contact.company,
        "status": contact.status,
        "account_value": contact.account_value,
        "churn_risk_score": contact.churn_risk_score,
        "last_contact_at": str(contact.last_contact_at)
    }

@app.get("/emails/all")
def get_all_emails(db: Session = Depends(get_db)):
    emails = db.query(Email).order_by(Email.timestamp.desc()).all()
    actions = {a.email_id: a for a in db.query(Action).all()}
    result = []
    for e in emails:
        action = actions.get(e.id)
        result.append({
            "message_id": e.message_id,
            "sender": e.sender,
            "subject": e.subject,
            "body": e.body,
            "timestamp": str(e.timestamp),
            "category": e.category,
            "urgency": e.urgency,
            "status": e.status,
            "sentiment_score": e.sentiment_score,
            "confidence": e.confidence,
            "requires_human": e.requires_human,
            "escalation_reason": action.agent_reasoning_log if action else None,
            "suggested_reply": action.proposed_content if action else None
        })
    return result

@app.get("/")
def root():
    return {"message": "CRM AI System is running!"}