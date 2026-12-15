from pathlib import Path
from collections import defaultdict

from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls,
)

repository_path = Path("storage/repositories/1")

analysis = analyze_repository(str(repository_path))
calls = resolve_repository_calls(analysis)

definitions = defaultdict(list)

for definition in analysis["definitions"]:
    if definition["type"] in ("function", "async_function", "class"):
        definitions[definition["name"]].append(definition)

print("\n========== POSSIBLE MISSED INTERNAL CALLS ==========\n")

count = 0

for call in calls:
    if call.get("resolution") == "internal":
        continue

    name = call["callee"].split(".")[-1]
    candidates = definitions.get(name, [])

    if not candidates:
        continue

    count += 1

    print(
        f"\nCall: {call['callee']}"
        f"\nCaller: {call['caller']}"
        f"\nFile: {call['file_path']}"
        f"\nLine: {call['line']}"
    )

    for candidate in candidates[:5]:
        print(
            f"  Candidate: {candidate['qualified_name']}"
            f" | {candidate.get('file_path')}"
            f" | {candidate.get('module')}"
        )

print(f"\nTotal possible missed internal calls: {count}")
