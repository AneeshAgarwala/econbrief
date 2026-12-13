
from fastapi import FastAPI

app = FastAPI(
    title="EconBrief API",
    description="Economic Research Intelligence Platform",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to EconBrief"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
