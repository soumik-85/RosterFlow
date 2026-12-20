from fastapi import FastAPI
from app.database import Base, engine
from app.routers import employees, brands, processes, assignments, rules, time_off, rosters, pods
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI(
    title="RosterFlow API",
    description="Smart Workforce Roster Management System",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def create_tables():
    # Prototype convenience. Replace with Alembic migrations before production.
    Base.metadata.create_all(bind=engine)

app.include_router(employees.router)
app.include_router(pods.router)
app.include_router(brands.router)
app.include_router(processes.router)
app.include_router(assignments.router)
app.include_router(rules.router)
app.include_router(time_off.router)
app.include_router(rosters.router)

@app.get("/")
def home():
    return {"message": "Welcome to RosterFlow!", "status": "Backend is running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
