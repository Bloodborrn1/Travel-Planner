from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ProjectPlace, TravelProject
from app.schemas import PlaceCreate, PlaceResponse, PlaceUpdate
from app.services.artic_api import ArticUnavailableError, fetch_artwork_title

router = APIRouter()

MAX_PLACES_PER_PROJECT = 10


def _get_project_or_404(project_id: int, db: Session) -> TravelProject:
    project = db.get(TravelProject, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def _get_place_or_404(project_id: int, place_id: int, db: Session) -> ProjectPlace:
    place = (
        db.query(ProjectPlace)
        .filter(ProjectPlace.id == place_id, ProjectPlace.project_id == project_id)
        .first()
    )
    if not place:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Place not found")
    return place


def _sync_project_completion(project: TravelProject) -> None:
    """Set is_completed=True when every place is visited, False otherwise."""
    if project.places and all(p.is_visited for p in project.places):
        project.is_completed = True
    else:
        project.is_completed = False


@router.post(
    "/projects/{project_id}/places",
    response_model=PlaceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_place(project_id: int, body: PlaceCreate, db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, db)

    if len(project.places) >= MAX_PLACES_PER_PROJECT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Project already has the maximum of {MAX_PLACES_PER_PROJECT} places",
        )

    duplicate = (
        db.query(ProjectPlace)
        .filter(
            ProjectPlace.project_id == project_id,
            ProjectPlace.external_id == body.external_id,
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This place is already in the project",
        )

    try:
        title = await fetch_artwork_title(body.external_id)
    except ArticUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )
    if title is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Artwork with id {body.external_id} not found in Art Institute of Chicago API",
        )

    place = ProjectPlace(external_id=body.external_id, title=title)
    project.places.append(place)  # keeps project.places in sync for the check below
    _sync_project_completion(project)
    db.commit()
    db.refresh(place)
    return place


@router.get("/projects/{project_id}/places", response_model=list[PlaceResponse])
def list_places(project_id: int, db: Session = Depends(get_db)):
    _get_project_or_404(project_id, db)
    return (
        db.query(ProjectPlace)
        .filter(ProjectPlace.project_id == project_id)
        .all()
    )


@router.get("/projects/{project_id}/places/{place_id}", response_model=PlaceResponse)
def get_place(project_id: int, place_id: int, db: Session = Depends(get_db)):
    _get_project_or_404(project_id, db)
    return _get_place_or_404(project_id, place_id, db)


@router.put("/projects/{project_id}/places/{place_id}", response_model=PlaceResponse)
def update_place(
    project_id: int,
    place_id: int,
    body: PlaceUpdate,
    db: Session = Depends(get_db),
):
    project = _get_project_or_404(project_id, db)
    place = _get_place_or_404(project_id, place_id, db)

    fields = body.model_dump(exclude_unset=True)
    if "notes" in fields:
        place.notes = fields["notes"]
    if "is_visited" in fields:
        place.is_visited = fields["is_visited"]

    _sync_project_completion(project)
    db.commit()
    db.refresh(place)
    return place
