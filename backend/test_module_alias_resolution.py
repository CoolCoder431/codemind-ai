from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls
)

repository_path = "test_fixtures"

analysis = analyze_repository(repository_path)
resolved_calls = resolve_repository_calls(analysis)

print("\n========== MODULE ALIAS RESOLUTION TEST ==========")

for call in resolved_calls:
    print(
        f"{call['caller']} -> "
        f"{call.get('target_file', 'UNRESOLVED')} :: "
        f"{call.get('target_function', 'UNRESOLVED')}"
    )

resolved = [
    call for call in resolved_calls
    if (call.get("target_function") or "").endswith("create_repository")
]

print("\nRESOLVED:", len(resolved))

if resolved:
    print("TEST PASSED")
else:
    print("TEST FAILED")
