from fastapi import FastAPI

from app.database import Base, engine
from app.routers import places, projects

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Travel Planner API",
    description="Manage travel projects and places from the Art Institute of Chicago.",
    version="1.0.0",
)

app.include_router(projects.router, tags=["Projects"])
app.include_router(places.router, tags=["Places"])


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
