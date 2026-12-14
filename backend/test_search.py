from app.services.vector_store import search_code

query = "Where is a new repository created and saved to the database?"

results = search_code(
    query=query,
    repository_id=1,
    limit=3
)

for index, result in enumerate(results, start=1):
    print(f"\nResult {index}")
    print("Similarity score:", result["score"])
    print("Function:", result["metadata"]["qualified_name"])
    print("File:", result["metadata"]["file_path"])
    print(
        "Lines:",
        result["metadata"]["start_line"],
        "-",
        result["metadata"]["end_line"]
    )
    print("Code:\n", result["content"])