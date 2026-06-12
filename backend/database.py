from sqlalchemy import create_engine, Column, String, Float, Boolean, DateTime, Text, Integer, ForeignKey
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()

class Contact(Base):
    __tablename__ = "contacts"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    name = Column(String)
    company = Column(String)
    status = Column(String, default="Active")
    account_value = Column(Float, default=0.0)
    churn_risk_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_contact_at = Column(DateTime, default=datetime.utcnow)

class Thread(Base):
    __tablename__ = "threads"
    id = Column(Integer, primary_key=True)
    thread_id = Column(String, unique=True, nullable=False)
    subject = Column(String)
    sender_email = Column(String)
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_updated_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="Open")
    assigned_to = Column(String)
    emails = relationship("Email", back_populates="thread")

class Email(Base):
    __tablename__ = "emails"
    id = Column(Integer, primary_key=True)
    thread_id = Column(Integer, ForeignKey("threads.id"))
    message_id = Column(String, unique=True, nullable=False)
    sender = Column(String)
    subject = Column(String)
    body = Column(Text)
    timestamp = Column(DateTime)
    sentiment_score = Column(Float)
    category = Column(String)
    urgency = Column(String)
    requires_human = Column(Boolean, default=False)
    confidence = Column(Float)
    status = Column(String, default="Received")
    thread = relationship("Thread", back_populates="emails")

class Action(Base):
    __tablename__ = "actions"
    id = Column(Integer, primary_key=True)
    email_id = Column(Integer, ForeignKey("emails.id"))
    agent_reasoning_log = Column(Text)
    action_type = Column(String)
    proposed_content = Column(Text)
    is_approved = Column(Boolean, default=False)
    approved_by = Column(String)
    executed_at = Column(DateTime)

class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    entity_type = Column(String)
    entity_id = Column(Integer)
    action = Column(String)
    performed_by = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Database setup
engine = create_engine("sqlite:///crm.db")
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()