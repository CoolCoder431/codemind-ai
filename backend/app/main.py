from fastapi import FastAPI
from app.api.routes import router as repository_router

app = FastAPI(
    title="CodeMind AI",
    description="AI-powered Codebase Intelligence Platform",
    version="0.1.0"
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to CodeMind AI",
        "status": "running"
    }


app.include_router(repository_router)