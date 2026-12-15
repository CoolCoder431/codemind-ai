# CodeMind AI Frontend

React + Vite frontend for the CodeMind AI backend. Uses the browser's native Fetch API (no Axios).

## Requirements

- Node.js 18+
- The CodeMind AI FastAPI backend running locally
- A repository registered and indexed in the backend for chat and analysis features

## Setup

```bash
npm install
cp .env.example .env
npm run dev
```

Open the URL printed by Vite (usually http://localhost:5173).

Set `VITE_API_BASE_URL` in `.env` if your backend is not at `http://127.0.0.1:8000`.

## Production build

```bash
npm run build
npm run preview
```

## Backend CORS

If the browser blocks API calls, configure FastAPI CORS to allow the Vite development origin `http://localhost:5173` (and `http://127.0.0.1:5173` if you use that address). Do not use wildcard origins with credentials.

## Implemented screens

- Overview dashboard
- Repository list, registration, and ingestion
- AI codebase chat
- Code intelligence graphs (React Flow)
- File/function impact analysis
- Function execution tracing
- Backend connection settings

## Notes

- The UI expects the backend routes under `/repositories/`.
- Graph rendering accepts `nodes` and `edges` arrays and recognizes common source/target field names.
- AI answers are displayed from `answer`, `response`, `result`, or `message`; unknown response shapes are shown as JSON.
- No authentication flow is included because the current backend API does not expose one in the documented interface.
