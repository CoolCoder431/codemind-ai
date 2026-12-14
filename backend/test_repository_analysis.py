
from app.services.repository_analyzer import analyze_repository

repository_path = "storage/repositories/1"

result = analyze_repository(repository_path)

print("TOTAL DEFINITIONS:", len(result["definitions"]))
print("TOTAL CALLS:", len(result["calls"]))

print("\nFUNCTION DEFINITIONS:")

for definition in result["definitions"]:
    print(
        definition["qualified_name"],
        "->",
        definition["file_path"]
    )

