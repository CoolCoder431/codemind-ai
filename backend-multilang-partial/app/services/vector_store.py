
import re
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PayloadSchemaType,
    Filter,
    FieldCondition,
    MatchValue,
)

from app.services.embedding_service import generate_embeddings


QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "code_chunks"
VECTOR_SIZE = 1536
EMBEDDING_BATCH_SIZE = 64
SCROLL_BATCH_SIZE = 256
MAX_KEYWORD_SCAN = 5000
MAX_CONTEXT_CHUNKS = 3

client = QdrantClient(url=QDRANT_URL)


STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "what", "how", "why", "when", "where", "which",
    "explain", "show", "describe", "tell", "me",
    "and", "or", "in", "on", "at", "to", "of",
    "for", "from", "with", "this", "that", "it",
    "does", "do", "can", "could", "would", "should",
    "function", "class", "method", "file", "code",
    "implementation", "actual", "relevant",
}


def initialize_collection():
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )

    for field_name, field_schema in [
        ("repository_id", PayloadSchemaType.INTEGER),
        ("index_version", PayloadSchemaType.KEYWORD),
    ]:
        client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name=field_name,
            field_schema=field_schema,
        )

    return "Collection initialized successfully"


def _repository_filter(repository_id: int):
    return Filter(
        must=[
            FieldCondition(
                key="repository_id",
                match=MatchValue(value=repository_id),
            )
        ]
    )


def _build_points(chunks, embeddings, repository_id, index_version=None):
    points = []

    for chunk, embedding in zip(chunks, embeddings):
        version = index_version or "legacy"

        point_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{repository_id}:{version}:{chunk['chunk_id']}",
            )
        )

        payload = {
            **chunk["metadata"],
            "repository_id": repository_id,
            "chunk_id": chunk["chunk_id"],
            "content": chunk["content"],
            "index_version": version,
        }

        points.append(
            PointStruct(
                id=point_id,
                vector=embedding,
                payload=payload,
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

        points = _build_points(batch, embeddings, repository_id)

        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True,
        )

        stored += len(points)

    return stored


def replace_repository_chunks(chunks: list[dict], repository_id: int):
    """Upload a new repository index before deleting older versions."""
    if not chunks:
        raise ValueError(
            "Cannot replace repository index with an empty chunk list"
        )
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
                new_version,
            )

            client.upsert(
                collection_name=COLLECTION_NAME,
                points=points,
                wait=True,
            )

            stored += len(points)

        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="repository_id",
                        match=MatchValue(value=repository_id),
                    )
                ],
                must_not=[
                    FieldCondition(
                        key="index_version",
                        match=MatchValue(value=new_version),
                    )
                ],
            ),
            wait=True,
        )

        return stored

    except Exception:
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="repository_id",
                        match=MatchValue(value=repository_id),
                    ),
                    FieldCondition(
                        key="index_version",
                        match=MatchValue(value=new_version),
                    ),
                ]
            ),
            wait=True,
        )
        raise


def _scroll_repository_points(repository_id: int):
    """Retrieve repository payloads for local keyword ranking."""

    points = []
    offset = None

    while len(points) < MAX_KEYWORD_SCAN:
        batch, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=_repository_filter(repository_id),
            limit=min(
                SCROLL_BATCH_SIZE,
                MAX_KEYWORD_SCAN - len(points),
            ),
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )

        points.extend(batch)

        if next_offset is None or not batch:
            break

        offset = next_offset

    return points


def _query_terms(query: str):
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", query.lower())

    return {
        token for token in tokens
        if token not in STOPWORDS and len(token) > 1
    }


def _keyword_score(query: str, terms: set[str], payload: dict):
    qualified_name = str(payload.get("qualified_name", "")).lower()
    symbol_name = str(payload.get("symbol_name", "")).lower()
    file_path = str(payload.get("file_path", "")).lower()
    content = str(payload.get("content", "")).lower()

    exact_match = False

    for term in terms:
        if term == qualified_name or term == symbol_name:
            exact_match = True
            break

        if term == qualified_name.split(".")[-1]:
            exact_match = True
            break

    if exact_match:
        return 1.0

    if not terms:
        return 0.0

    matched = 0.0

    for term in terms:
        if term in qualified_name or term in symbol_name:
            matched += 1.0
        elif term in file_path:
            matched += 0.7
        elif term in content:
            matched += 0.4

    return min(matched / len(terms), 1.0)


def _format_result(point, semantic_score=0.0, keyword_score=0.0):
    payload = point.payload or {}

    return {
        "point_id": str(point.id),
        "score": round(
            0.55 * ((semantic_score + 1) / 2)
            + 0.45 * keyword_score,
            4,
        ),
        "semantic_score": round(semantic_score, 4),
        "keyword_score": round(keyword_score, 4),
        "retrieval_type": "hybrid",
        "content": payload.get("content", ""),
        "chunk_id": payload.get("chunk_id", ""),
        "metadata": {
            "repository_id": payload.get("repository_id"),
            "file_path": payload.get("file_path", ""),
            "symbol_name": payload.get("symbol_name", ""),
            "qualified_name": payload.get("qualified_name", ""),
            "symbol_type": payload.get("symbol_type", ""),
            "language": payload.get("language", "unknown"),
            "start_line": payload.get("start_line", 0),
            "end_line": payload.get("end_line", 0),
            "arguments": payload.get("arguments", []),
            "imports": payload.get("imports", []),
            "docstring": payload.get("docstring"),
        },
    }


def search_code(query: str, repository_id: int, limit: int = 5):
    if not query.strip():
        raise ValueError("Search query cannot be empty")

    if limit < 1:
        raise ValueError("Limit must be greater than zero")

    query_vector = generate_embeddings([query])[0]

    semantic_response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=_repository_filter(repository_id),
        limit=max(limit * 3, 15),
        with_payload=True,
        with_vectors=False,
    )

    semantic_points = {
        str(point.id): point
        for point in semantic_response.points
    }

    all_points = _scroll_repository_points(repository_id)
    terms = _query_terms(query)

    ranked = {}

    for point in all_points:
        payload = point.payload or {}
        keyword_score = _keyword_score(query, terms, payload)

        if keyword_score > 0:
            ranked[str(point.id)] = (
                point,
                0.0,
                keyword_score,
            )

    for point_id, point in semantic_points.items():
        semantic_score = float(point.score or 0.0)
        keyword_score = _keyword_score(
            query,
            terms,
            point.payload or {},
        )

        ranked[point_id] = (
            point,
            semantic_score,
            keyword_score,
        )

    primary_results = []

    for point, semantic_score, keyword_score in ranked.values():
        result = _format_result(
            point,
            semantic_score,
            keyword_score,
        )

        # Explicit function/class matches should rank first.
        if keyword_score >= 1.0:
            result["score"] = max(result["score"], 0.98)

        primary_results.append(result)

    primary_results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    selected = primary_results[:limit]
    selected_ids = {
        result["point_id"] for result in selected
    }

    # Add nearby symbols from the same files as additional context.
    expanded = []

    for result in selected:
        if len(expanded) >= MAX_CONTEXT_CHUNKS:
            break

        metadata = result["metadata"]
        file_path = metadata["file_path"]

        if not file_path:
            continue

        primary_line = metadata["start_line"]

        related = []

        for point in all_points:
            if str(point.id) in selected_ids:
                continue

            payload = point.payload or {}

            if payload.get("file_path") != file_path:
                continue

            if not payload.get("content"):
                continue

            start_line = payload.get("start_line", 0)
            distance = abs(start_line - primary_line)

            related.append((distance, point))

        related.sort(key=lambda item: item[0])

        if related:
            _, point = related[0]

            context_result = _format_result(point)
            context_result["retrieval_type"] = "same_file_context"
            context_result["score"] = round(
                result["score"] * 0.85,
                4,
            )

            selected_ids.add(context_result["point_id"])
            expanded.append(context_result)

    return selected + expanded
