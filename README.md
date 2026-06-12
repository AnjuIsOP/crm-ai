# CRM AI Intelligence System

An AI-powered Customer Relationship Management system that autonomously monitors a high-volume inbox, triages emails with multi-dimensional intelligence, and surfaces real-time business insights.

## Tech Stack

| Layer      | Technology          | Reason                              |
|------------|---------------------|-------------------------------------|
| Backend    | Python + FastAPI    | Fast, modern, great for APIs        |
| Database   | SQLite + SQLAlchemy | Simple setup, no external DB needed |
| AI/LLM     | Groq (Llama 3.1)    | Free tier, fast inference           |
| Vector DB  | ChromaDB (local)    | No external service needed          |
| Embeddings | all-MiniLM-L6-v2    | Runs locally, no API cost           |
| Frontend   | HTML + CSS + JS     | No framework needed for this scope  |
## Setup Instructions

### 1. Clone and install
```bash
git clone 
cd crm-ai/backend
pip install fastapi uvicorn groq chromadb sqlalchemy python-dotenv aiofiles
```

### 2. Environment variables
Create a `.env` file in the `backend` folder:

    GROQ_API_KEY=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

### 3. Initialize database

    python database.py

### 4. Seed knowledge base

    python rag.py

### 5. Load email dataset

    python seed_emails.py

### 6. Classify all emails with AI

    python reclassify_all.py

### 7. Start the server

    python -m uvicorn main:app --reload

### 8. Open the dashboard

Visit: http://127.0.0.1:8000/ui

## Architecture

    Email Input (JSON)
           |
    POST /api/ingest
           |
    Heuristic Pre-filter (sub-10ms)
      |-- Spam → ignored
      |-- Internal → separate inbox
      └-- Security → critical queue
           |
    LLM Classification Engine (Groq / Llama 3.1)
      |-- RAG Context (ChromaDB vector search)
      |-- Thread History
      └-- Structured JSON output
           |
    SQLite Database
      |-- emails table
      |-- threads table
      |-- contacts table
      └-- actions table
           |
    REST API (FastAPI)
           |
    Frontend Dashboard (HTML/CSS/JS)

## Key Features

- Email Ingestion: POST /api/ingest with deduplication and schema validation
- Heuristic Filter: Sub-10ms spam, security, and internal email detection
- AI Classification: Category, sentiment, urgency, confidence scoring
- RAG Pipeline: 6 policy documents chunked and embedded in ChromaDB
- Thread Awareness: Full conversation history passed to LLM before classification
- Frontend Dashboard: Filterable inbox with AI classification badges

## Special Scenario Handling

| Scenario               | Handling                                                |
|------------------------|---------------------------------------------------------|
| Ransomware (msg_038)   | Security category, Critical urgency, never auto-replied |
| GDPR Request (msg_052) | Compliance category, High urgency, requires human       |
| Karen churn threat     | Complaint, High urgency, escalation reason logged       |
| Spam emails            | Filtered by heuristics, never auto-replied              |
| Duplicate emails       | Idempotent ingestion via message_id check               |

## API Endpoints

| Method | Endpoint         | Description                       |
|--------|------------------|-----------------------------------|
| POST   | /api/ingest      | Ingest new email                  |
| GET    | /dashboard/stats | System statistics                 |
| GET    | /emails/all      | All emails with AI classification |
| GET    | /threads/{email} | Thread history for a contact      |
| GET    | /contacts/{email}| Contact profile                   |
| GET    | /ui              | Frontend dashboard                |
| GET    | /docs            | Auto-generated API docs (Swagger) |

## Trade-offs and Decisions

SQLite over PostgreSQL: Chosen for simplicity and zero setup. In production, would switch to PostgreSQL with pgvector for vector storage.

Groq/Llama over OpenAI: Free tier with generous limits. GPT-4 would give better classification accuracy but at significant cost for 60+ emails.

Local ChromaDB over Pinecone: No API key or external service needed. At scale, Pinecone or Weaviate would give better performance.

1 request per second rate limiting: Prevents Groq free tier exhaustion during bulk classification. In production would use async processing with a job queue.

## Known Limitations

- No real-time WebSocket updates (uses 30 second polling)
- Web intelligence scraping not implemented
- Agent reasoning traces not yet exposed in UI
- No authentication on API endpoints
- Sentiment scores currently default to 0.0 — a more fine-tuned prompt would improve this