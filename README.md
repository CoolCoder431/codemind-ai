# CodeMind AI

**AI-powered Codebase Intelligence Platform**

CodeMind AI helps developers understand and explore GitHub repositories using AI-powered code search, repository analysis, dependency graphs, and execution-flow tracing.

## Features

- **GitHub Repository Integration** — Register and clone GitHub repositories.
- **Codebase Indexing** — Scan Python files, parse code, generate chunks, and store embeddings.
- **AI Codebase Q&A** — Ask natural-language questions about indexed code with source references.
- **Code Intelligence** — Analyze functions, classes, imports, dependencies, and function calls.
- **Impact Analysis** — Identify direct and indirect dependents of files and callers of functions.
- **Execution Flow Tracing** — Trace function calls with configurable depth and node limits.
- **Hybrid Retrieval** — Combine semantic and keyword-based code search.

## Technology Stack

| Component | Technology |
|---|---|
| Backend API | Python, FastAPI |
| Database | MySQL |
| ORM | SQLAlchemy (async) |
| Migrations | Alembic |
| Vector Database | Qdrant |
| Embeddings | OpenAI |
| LLM | OpenAI GPT-4o-mini |
| Code Analysis | Python AST |

## Architecture

1. Register a GitHub repository through the API.
2. Clone and scan the repository.
3. Parse Python source files and generate code chunks.
4. Generate embeddings and store them in Qdrant.
5. Retrieve relevant code using hybrid search.
6. Generate AI answers with source references.
7. Analyze dependencies, call relationships, and execution flows.

## Project Structure

```text
codemind-ai/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── alembic/
│   ├── requirements.txt
│   └── alembic.ini
└── README.md
```

## Prerequisites

- Python 3.13+
- MySQL
- Docker
- Qdrant
- OpenAI API key

## Setup

Clone the repository:

```bash
git clone https://github.com/CoolCoder431/codemind-ai.git
cd codemind-ai/backend
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a MySQL database:

```sql
CREATE DATABASE codemind_ai;
```

Create `backend/.env`:

```env
DATABASE_URL=mysql+asyncmy://YOUR_USER:YOUR_PASSWORD@localhost:3306/codemind_ai
OPENAI_API_KEY=your_openai_api_key
```

Configure and start Qdrant using Docker:

```bash
docker run -d \
  --name codemind-qdrant \
  -p 6333:6333 \
  -p 6334:6334 \
  qdrant/qdrant
```

Run database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/repositories/` | List repositories |
| POST | `/repositories/` | Register a repository |
| GET | `/repositories/{repo_id}` | Get repository details |
| POST | `/repositories/{repo_id}/ingest` | Clone and index repository |
| POST | `/repositories/{repo_id}/ask` | Ask questions about code |
| GET | `/repositories/{repo_id}/analysis` | Analyze codebase |
| GET | `/repositories/{repo_id}/impact/file` | Analyze file impact |
| GET | `/repositories/{repo_id}/impact/function` | Analyze function impact |
| GET | `/repositories/{repo_id}/trace/function` | Trace function execution flow |

## Testing

Run the backend test suite:

```bash
python -m pytest -q
```

## Project Status

Backend development is ongoing. The current implementation focuses on repository ingestion, AI-powered codebase Q&A, static code analysis, impact analysis, and execution-flow tracing.

---

**Author:** [CoolCoder431](https://github.com/CoolCoder431)