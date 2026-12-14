
from app.services.analysis_service import (
    analyze_codebase,
    analyze_file_impact,
    analyze_function_impact
)


repository_path = "app"

print("\n========== UNIFIED CODEBASE ANALYSIS ==========")

result = analyze_codebase(repository_path)

print("\nSUMMARY:")
for key, value in result["summary"].items():
    print(f"{key}: {value}")

print("\n========== FILE IMPACT ==========")

file_impact = analyze_file_impact(
    repository_path,
    "core/database.py"
)

print(file_impact)

print("\n========== FUNCTION IMPACT ==========")

function_impact = analyze_function_impact(
    repository_path,
    "services/repository_service.py::create_repository"
)

print(function_impact)
