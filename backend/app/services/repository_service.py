
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.models.repository import Repository


async def get_all_repositories(db: AsyncSession):
    result = await db.execute(
        select(Repository)
    )

    return result.scalars().all()


async def get_repository_by_id(
    repo_id: int,
    db: AsyncSession
):
    result = await db.execute(
        select(Repository).where(
            Repository.id == repo_id
        )
    )

    return result.scalar_one_or_none()


async def create_repository(repository: dict, db: AsyncSession):
    new_repository = Repository(**repository)
    db.add(new_repository)

    try:
        await db.commit()
        await db.refresh(new_repository)
    except IntegrityError:
        await db.rollback()
        raise

    return new_repository
