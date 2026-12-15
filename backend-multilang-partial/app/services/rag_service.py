
from app.services.vector_store import search_code
from app.services.llm_service import generate_answer


MAX_CONTEXT_CHARS = 30000


def answer_repository_question(
    question: str,
    repository_id: int,
    limit: int = 5,
):
    if not question.strip():
        raise ValueError("Question cannot be empty")

    retrieved_chunks = search_code(
        query=question,
        repository_id=repository_id,
        limit=limit,
    )

    if not retrieved_chunks:
        return {
            "answer": "I couldn't find relevant code in this repository.",
            "sources": [],
        }

    context_parts = []
    sources = []
    current_context_size = 0

    for chunk in retrieved_chunks:
        metadata = chunk["metadata"]

        source = {
            "file_path": metadata["file_path"],
            "function": metadata["qualified_name"],
            "symbol_type": metadata["symbol_type"],
            "language": metadata.get("language", "unknown"),
            "start_line": metadata["start_line"],
            "end_line": metadata["end_line"],
            "retrieval_type": chunk["retrieval_type"],
            "combined_score": chunk["score"],
            "semantic_score": chunk["semantic_score"],
            "keyword_score": chunk["keyword_score"],
        }

        code_context = f"""
Source type: {chunk['retrieval_type']}
File: {source['file_path']}
Symbol: {source['function']}
Symbol type: {source['symbol_type']}
Language: {source['language']}
Lines: {source['start_line']}-{source['end_line']}
Arguments: {metadata['arguments']}
Docstring: {metadata['docstring']}
Imports: {metadata['imports']}

Code:
{chunk['content']}
"""

        if current_context_size + len(code_context) > MAX_CONTEXT_CHARS:
            break

        context_parts.append(code_context)
        sources.append(source)
        current_context_size += len(code_context)

    context = f"""
You are CodeMind AI, a codebase intelligence assistant.

Answer using only the supplied repository source code.

Rules:
1. Never invent functions, classes, files, or implementation details.
2. If a requested function is absent from the context, explicitly say so.
3. Prioritize exact function and class definitions over semantically similar code.
4. Explain execution flow in the actual order supported by the code.
5. Distinguish directly retrieved code from additional same-file context.
6. Include file paths and line ranges when discussing implementation.
7. If evidence is insufficient, clearly identify what is missing.
8. Do not claim that an inferred behavior is directly implemented.

Retrieved repository code:

{"".join(context_parts)}
"""

    answer = generate_answer(question, context)

    return {
        "answer": answer,
        "sources": sources,
    }
