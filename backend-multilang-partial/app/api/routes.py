
from pathlib import Path, PurePosixPath

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from starlette.concurrency import run_in_threadpool
from app.services.ingestion_service import ingest_codebase
from app.services.call_graph import (
    find_direct_callers,
    find_all_callers,
    trace_execution_flow
)

from app.schemas.repository import (
    RepositoryCreate,
    RepositoryResponse,
    RepositoryQuestion,
    CodebaseAnalysisResponse,
    FileImpactResponse,
    FunctionImpactResponse
)



from app.services.rag_service import answer_repository_question
from app.services.github_service import clone_repository
from app.services.repository_service import (
    get_all_repositories,
    get_repository_by_id,
    create_repository as save_repository
)

from app.services.analysis_service import analyze_codebase

from app.services.dependency_graph import (
    find_dependents,
    find_all_dependents
)


from app.api.dependencies import DatabaseSession


router = APIRouter(
    prefix="/repositories",
    tags=["Repositories"]
)


def get_repository_path(repo_id: int) -> Path:
    """Return the local directory of a cloned repository."""
    backend_path = Path(__file__).resolve().parents[2]

    return (
        backend_path
        / "storage"
        / "repositories"
        / str(repo_id)
    )


async def get_existing_repository(repo_id: int, db):
    repository = await get_repository_by_id(repo_id, db)

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    return repository


def get_analysis_path(repo_id: int) -> str:
    repository_path = get_repository_path(repo_id)

    if not repository_path.is_dir():
        raise HTTPException(
            status_code=409,
            detail="Repository has not been cloned. Run ingestion first."
        )

    return str(repository_path)


@router.get("/", response_model=list[RepositoryResponse])
async def list_repositories(db: DatabaseSession):
    return await get_all_repositories(db)


@router.post(
    "/",
    response_model=RepositoryResponse,
    status_code=201
)
async def create_repository(
    repository: RepositoryCreate,
    db: DatabaseSession
):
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
    return await get_existing_repository(repo_id, db)



@router.post("/{repo_id}/ingest")
async def ingest_repository(
    repo_id: int,
    db: DatabaseSession
):
    repository = await get_existing_repository(repo_id, db)

    if repository.ingestion_status == "processing":
        raise HTTPException(
            status_code=409,
            detail="Repository ingestion is already in progress"
        )

    repository.ingestion_status = "processing"
    repository.ingestion_error = None
    await db.commit()

    try:
        repository_path = get_repository_path(repo_id)

        if not repository_path.is_dir():
            await clone_repository(
                repo_id,
                repository.github_url
            )

        result = await run_in_threadpool(
            ingest_codebase,
            str(repository_path),
            repo_id
        )

        repository.ingestion_status = "completed"
        repository.ingestion_error = None
        repository.scanned_files = result["scanned_files"]
        repository.parsed_files = result["parsed_files"]
        repository.total_chunks = result["stored_chunks"]
        repository.language = ", ".join(
            language.title() for language in result.get("languages", {})
        ) or "Unknown"
        repository.indexed_at = datetime.now(timezone.utc)

        await db.commit()

        return result

    except Exception as error:
        print("INGESTION ERROR:", repr(error))

        await db.rollback()

        repository = await get_existing_repository(repo_id, db)

        repository.ingestion_status = "failed"
        repository.ingestion_error = (
            "Repository ingestion failed. Check server logs for details."
        )

        await db.commit()

        if isinstance(error, ValueError):
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        raise HTTPException(
            status_code=500,
            detail="Repository ingestion failed"
        )



@router.post("/{repo_id}/ask")
async def ask_repository(
    repo_id: int,
    request: RepositoryQuestion,
    db: DatabaseSession
):
    await get_existing_repository(repo_id, db)

    try:
        return await run_in_threadpool(
            answer_repository_question,
            question=request.question,
            repository_id=repo_id,
            limit=request.limit
        )

    except Exception as e:
        print("RAG ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to generate repository answer"
        )


# ==========================================
# REPOSITORY INTELLIGENCE
# ==========================================

@router.get(
    "/{repo_id}/analysis",
    response_model=CodebaseAnalysisResponse
)
async def get_codebase_analysis(
    repo_id: int,
    db: DatabaseSession
):
    await get_existing_repository(repo_id, db)

    repository_path = get_analysis_path(repo_id)

    try:
        return await run_in_threadpool(
            analyze_codebase,
            repository_path
        )

    except Exception as e:
        print("CODEBASE ANALYSIS ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to analyze repository"
        )


@router.get(
    "/{repo_id}/impact/file",
    response_model=FileImpactResponse
)
async def get_file_impact(
    repo_id: int,
    db: DatabaseSession,
    path: str = Query(..., min_length=1)
):
    await get_existing_repository(repo_id, db)

    normalized_path = path.replace("\\", "/")
    parsed_path = PurePosixPath(normalized_path)

    if parsed_path.is_absolute() or ".." in parsed_path.parts:
        raise HTTPException(
            status_code=400,
            detail="Invalid file path"
        )

    normalized_path = parsed_path.as_posix()
    repository_path = get_analysis_path(repo_id)

    try:
        analysis = await run_in_threadpool(
            analyze_codebase,
            repository_path
        )

        available_files = {
            node["id"]
            for node in analysis["dependency_graph"]["nodes"]
        }

        if normalized_path not in available_files:
            raise HTTPException(
                status_code=404,
                detail="File not found in the analyzed codebase"
            )

        return {
            "target_file": normalized_path,
            "direct_dependents": find_dependents(
                analysis["dependency_graph"],
                normalized_path
            ),
            "all_dependents": find_all_dependents(
                analysis["dependency_graph"],
                normalized_path
            )
        }

    except HTTPException:
        raise

    except Exception as e:
        print("FILE IMPACT ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to analyze file impact"
        )


@router.get(
    "/{repo_id}/impact/function",
    response_model=FunctionImpactResponse
)
async def get_function_impact(
    repo_id: int,
    db: DatabaseSession,
    function_id: str = Query(... , min_length=1)
):
    await get_existing_repository(repo_id, db)

    repository_path = get_analysis_path(repo_id)

    try:
        analysis = await run_in_threadpool(
            analyze_codebase,
            repository_path
        )

        available_functions = {
            node["id"]
            for node in analysis["call_graph"]["nodes"]
            if node.get("type") == "function"
        }

        if function_id not in available_functions:
            raise HTTPException(
                status_code=404,
                detail="Function not found in the analyzed codebase"
            )

        return {
            "target_function": function_id,
            "direct_callers": find_direct_callers(
                analysis["call_graph"],
                function_id
            ),
            "all_callers": find_all_callers(
                analysis["call_graph"],
                function_id
            )
        }

    except HTTPException:
        raise

    except Exception as e:
        print("FUNCTION IMPACT ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to analyze function impact"
        )



@router.get("/{repo_id}/trace/function")
async def trace_repository_function(
    repo_id: int,
    db: DatabaseSession,
    function_id: str = Query(..., min_length=1),
    max_depth: int = Query(5, ge=1, le=10),
    max_nodes: int = Query(100, ge=1, le=500)
):
    await get_existing_repository(repo_id, db)
    repository_path = get_analysis_path(repo_id)

    try:
        analysis = await run_in_threadpool(
            analyze_codebase,
            repository_path
        )

        available_functions = {
            node["id"]
            for node in analysis["call_graph"]["nodes"]
            if node.get("type") == "function"
        }

        if function_id not in available_functions:
            raise HTTPException(
                status_code=404,
                detail="Function not found in the analyzed codebase"
            )

        return await run_in_threadpool(
            trace_execution_flow,
            analysis["call_graph"],
            function_id,
            max_depth,
            max_nodes
        )

    except HTTPException:
        raise

    except Exception as e:
        print("EXECUTION TRACE ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to trace function execution"
        )
