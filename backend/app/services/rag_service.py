from app.services.vector_store import search_code
from app.services.llm_service import generate_answer


def answer_repository_question(
    question: str,
    repository_id: int,
    limit: int = 5
):
    retrieved_chunks = search_code(
        query=question,
        repository_id=repository_id,
        limit=limit
    )

    if not retrieved_chunks:
        return {
            "answer": "I couldn't find relevant code in this repository.",
            "sources": []
        }

    context_parts = []
    sources = []

    for chunk in retrieved_chunks:
        metadata = chunk["metadata"]

        source = {
            "file_path": metadata["file_path"],
            "function": metadata["qualified_name"],
            "start_line": metadata["start_line"],
            "end_line": metadata["end_line"],
            "similarity_score": chunk["score"]
        }

        sources.append(source)

        context_parts.append(
            f"""
File: {source['file_path']}
Function: {source['function']}
Lines: {source['start_line']}-{source['end_line']}

Code:
{chunk['content']}
"""
        )

    context = "\n\n".join(context_parts)

    answer = generate_answer(question, context)

    return {
        "answer": answer,
        "sources": sources
    }