from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ProjectPlace, TravelProject
from app.routers.places import MAX_PLACES_PER_PROJECT
from app.schemas import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.artic_api import ArticUnavailableError, fetch_artwork_title

router = APIRouter()


def _get_project_or_404(project_id: int, db: Session) -> TravelProject:
    project = db.get(TravelProject, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    place_ids = body.place_ids or []

    if len(place_ids) > MAX_PLACES_PER_PROJECT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot add more than {MAX_PLACES_PER_PROJECT} places to a project",
        )

    if len(place_ids) != len(set(place_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate place IDs in request",
        )

    # Validate all external IDs against the Art Institute API
    resolved: list[tuple[int, str]] = []
    for external_id in place_ids:
        try:
            title = await fetch_artwork_title(external_id)
        except ArticUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            )
        if title is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Artwork with id {external_id} not found in Art Institute of Chicago API",
            )
        resolved.append((external_id, title))

    project = TravelProject(
        name=body.name,
        description=body.description,
        start_date=body.start_date,
    )
    db.add(project)
    db.flush()  # get project.id before adding places

    for external_id, title in resolved:
        db.add(ProjectPlace(project_id=project.id, external_id=external_id, title=title))

    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=ProjectListResponse)
def list_projects(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.query(TravelProject).count()
    items = db.query(TravelProject).offset(offset).limit(limit).all()
    return ProjectListResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return _get_project_or_404(project_id, db)


@router.put("/projects/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, body: ProjectUpdate, db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, db)

    fields = body.model_dump(exclude_unset=True)
    if "name" in fields and fields["name"] is not None:
        project.name = fields["name"]
    if "description" in fields:
        project.description = fields["description"]
    if "start_date" in fields:
        project.start_date = fields["start_date"]

    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, db)

    if any(p.is_visited for p in project.places):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a project that has visited places",
        )

    db.delete(project)
    db.commit()
