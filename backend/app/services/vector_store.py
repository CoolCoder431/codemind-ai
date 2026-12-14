
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PayloadSchemaType,
    Filter,
    FieldCondition,
    MatchValue
)

from app.services.embedding_service import generate_embeddings


QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "code_chunks"
VECTOR_SIZE = 1536
EMBEDDING_BATCH_SIZE = 64

client = QdrantClient(url=QDRANT_URL)


def initialize_collection():
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )

    for field_name, field_schema in [
        ("repository_id", PayloadSchemaType.INTEGER),
        ("index_version", PayloadSchemaType.KEYWORD)
    ]:
        client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name=field_name,
            field_schema=field_schema
        )

    return "Collection initialized successfully"


def _build_points(chunks, embeddings, repository_id, index_version=None):
    points = []

    for chunk, embedding in zip(chunks, embeddings):
        version = index_version or "legacy"

        point_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{repository_id}:{version}:{chunk['chunk_id']}"
            )
        )

        payload = {
            "repository_id": repository_id,
            "chunk_id": chunk["chunk_id"],
            "content": chunk["content"],
            "index_version": version,
            **chunk["metadata"]
        }

        points.append(
            PointStruct(
                id=point_id,
                vector=embedding,
                payload=payload
            )
        )

    return points


def store_code_chunks(chunks: list[dict], repository_id: int):
    """Store chunks without deleting existing repository vectors."""

    if not chunks:
        return 0

    initialize_collection()

    stored = 0

    for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
        batch = chunks[start:start + EMBEDDING_BATCH_SIZE]

        embeddings = generate_embeddings(
            [chunk["content"] for chunk in batch]
        )

        points = _build_points(
            batch,
            embeddings,
            repository_id
        )

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True
        )

        stored += len(points)

    return stored


def replace_repository_chunks(
    chunks: list[dict],
    repository_id: int
):
    """
    Build a new version of a repository index.
    Remove the previous version only after the new one is uploaded.
    """

    initialize_collection()

    new_version = str(uuid.uuid4())
    stored = 0

    try:
        for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
            batch = chunks[start:start + EMBEDDING_BATCH_SIZE]

            embeddings = generate_embeddings(
                [chunk["content"] for chunk in batch]
            )

            points = _build_points(
                batch,
                embeddings,
                repository_id,
                new_version
            )

            client.upsert(
                collection_name=COLLECTION_NAME,
                points=points,
                wait=True
            )

            stored += len(points)

        # New index is ready. Remove all older versions.
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="repository_id",
                        match=MatchValue(value=repository_id)
                    )
                ],
                must_not=[
                    FieldCondition(
                        key="index_version",
                        match=MatchValue(value=new_version)
                    )
                ]
            ),
            wait=True
        )

        return stored

    except Exception:
        # Remove an incomplete new version.
        # The old index remains available if its deletion
        # has not already completed.
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="repository_id",
                        match=MatchValue(value=repository_id)
                    ),
                    FieldCondition(
                        key="index_version",
                        match=MatchValue(value=new_version)
                    )
                ]
            ),
            wait=True
        )

        raise


def search_code(query: str, repository_id: int, limit: int = 5):
    if not query.strip():
        raise ValueError("Search query cannot be empty")

    query_vector = generate_embeddings([query])[0]

    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=Filter(
            must=[
                FieldCondition(
                    key="repository_id",
                    match=MatchValue(value=repository_id)
                )
            ]
        ),
        limit=limit,
        with_payload=True,
        with_vectors=False
    )

    results = []

    for point in response.points:
        results.append({
            "score": point.score,
            "content": point.payload["content"],
            "chunk_id": point.payload["chunk_id"],
            "metadata": {
                "repository_id": point.payload["repository_id"],
                "file_path": point.payload["file_path"],
                "qualified_name": point.payload["qualified_name"],
                "symbol_type": point.payload["symbol_type"],
                "start_line": point.payload["start_line"],
                "end_line": point.payload["end_line"]
            }
        })

    return results
