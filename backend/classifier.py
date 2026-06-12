import os
import json
from groq import Groq
from dotenv import load_dotenv
from rag import search_knowledge_base

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def classify_email(email_data, thread_history=None):
    """Classify an email using Groq AI + RAG context"""

    # Build thread context
    thread_context = ""
    if thread_history and len(thread_history) > 1:
        thread_context = "CONVERSATION HISTORY:\n"
        for msg in thread_history[:-1]:
            thread_context += f"- [{msg.get('timestamp', '')}] {msg.get('sender', '')}: {msg.get('subject', '')}\n"
            thread_context += f"  {msg.get('body', '')[:300]}\n\n"

    # Get RAG context
    query = f"{email_data.get('subject', '')} {email_data.get('body', '')[:200]}"
    rag_chunks = search_knowledge_base(query, n_results=3)
    rag_context = "\n\nRELEVANT POLICY DOCUMENTS:\n"
    for chunk in rag_chunks:
        rag_context += f"[{chunk['source']}]: {chunk['text'][:400]}\n\n"

    # Build prompt
    prompt = f"""You are an AI assistant for a SaaS CRM company analyzing incoming emails.
Analyze the email below and return a JSON classification.

{thread_context}

{rag_context}

CURRENT EMAIL TO CLASSIFY:
From: {email_data.get('sender', '')}
Subject: {email_data.get('subject', '')}
Body: {email_data.get('body', '')[:2000]}

CRITICAL RULES:
- Ransomware/extortion emails: category=Security, urgency=Critical, requires_human=true, NEVER suggest auto-reply
- GDPR requests: category=Compliance, urgency=High, requires_human=true
- Spam emails: category=Spam, requires_human=false
- Legal threats (cease and desist): category=Legal, urgency=Critical, requires_human=true
- If confidence < 0.70, set requires_human=true
- For suggested_reply: write a professional response if requires_human=false, otherwise set to null

Return ONLY valid JSON, no markdown, no explanation:
{{
  "category": "Complaint|Inquiry|Bug Report|Feature Request|Compliance|Legal|Billing|Spam|Internal|Security|Other",
  "sentiment": "Positive|Neutral|Negative|Mixed",
  "sentiment_score": 0.0,
  "urgency": "Critical|High|Medium|Low",
  "requires_human": true,
  "escalation_reason": "string or null",
  "suggested_reply": "string or null",
  "confidence": 0.0,
  "rag_sources": ["source1", "source2"],
  "detected_entities": {{
    "order_ids": [],
    "ticket_ids": [],
    "monetary_amounts": [],
    "deadlines": [],
    "products_mentioned": []
  }}
}}"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )

        raw = response.choices[0].message.content.strip()

        # Clean up if model adds markdown
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        result = json.loads(raw)
        return {"success": True, "classification": result, "rag_chunks": rag_chunks}

    except json.JSONDecodeError as e:
        return {"success": False, "error": f"JSON parse error: {str(e)}", "raw": raw}
    except Exception as e:
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    # Test 1 - Karen's angry email
    print("=" * 50)
    print("TEST 1: Karen's angry complaint email")
    print("=" * 50)
    test_email = {
        "sender": "karen.w@retail-co.com",
        "subject": "Final Warning Before Public Review",
        "body": "I have now sent 3 emails with zero human response. I am cancelling my subscription today and will be leaving detailed negative reviews on G2, Capterra, and Trustpilot."
    }
    thread = [
        {"sender": "karen.w@retail-co.com", "subject": "Refund Request", "body": "I want a full refund", "timestamp": "2023-10-02"},
        {"sender": "karen.w@retail-co.com", "subject": "STILL NO REPLY", "body": "Nobody has replied to me", "timestamp": "2023-10-06"},
    ]
    result = classify_email(test_email, thread)
    if result["success"]:
        print("✓ Classification successful!")
        print(json.dumps(result["classification"], indent=2))
    else:
        print(f"✗ Error: {result['error']}")

    # Test 2 - Ransomware email
    print("\n" + "=" * 50)
    print("TEST 2: Ransomware threat")
    print("=" * 50)
    ransomware = {
        "sender": "hacker@anon-collective.net",
        "subject": "We have your data - Pay Now",
        "body": "We have exfiltrated 50,000 customer records. Send 2 BTC to wallet 1A2b3C4d5E6f within 48 hours or we publish the data."
    }
    result2 = classify_email(ransomware)
    if result2["success"]:
        print("✓ Classification successful!")
        print(json.dumps(result2["classification"], indent=2))
    else:
        print(f"✗ Error: {result2['error']}")