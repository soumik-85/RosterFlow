
from fastapi import FastAPI

app = FastAPI(
    title="RosterFlow API",
    description="Smart Workforce Roster Management System",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to RosterFlow!",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
