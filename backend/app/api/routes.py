
from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError
from app.services.github_service import clone_repository
from app.schemas.repository import (
    RepositoryCreate,
    RepositoryResponse
)

from app.services.repository_service import (
    get_all_repositories,
    get_repository_by_id,
    create_repository as save_repository
)

from app.api.dependencies import DatabaseSession


router = APIRouter(
    prefix="/repositories",
    tags=["Repositories"]
)


@router.get("/", response_model=list[RepositoryResponse])
async def list_repositories(db: DatabaseSession):
    return await get_all_repositories(db)


@router.post("/", response_model=RepositoryResponse, status_code=201)
async def create_repository(repository: RepositoryCreate, db: DatabaseSession):
    try:
        return await save_repository(
            {
                "name": repository.name,
                "github_url": str(repository.github_url),
                "language": "Unknown"
            },
            db
        )
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="A repository with this GitHub URL already exists"
        )


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def retrieve_repository(
    repo_id: int,
    db: DatabaseSession
):
    repository = await get_repository_by_id(
        repo_id,
        db
    )

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    return repository


@router.post("/{repo_id}/ingest")
async def ingest_repository(repo_id: int, db: DatabaseSession):

    repository = await get_repository_by_id(repo_id, db)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    try:
        path = await clone_repository(
            repo_id,
            repository.github_url
        )

        return {
            "message": "Repository cloned successfully",
            "repository_id": repo_id,
            "status": "cloned"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except FileExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))

    except RuntimeError as e:
        print("GITHUB CLONE ERROR:", repr(e))
        raise HTTPException(status_code=502, detail=str(e))
