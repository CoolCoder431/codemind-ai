
from typing import Any
from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class RepositoryCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    github_url: HttpUrl


class RepositoryQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    limit: int = Field(default=5, ge=1, le=10)



class RepositoryResponse(BaseModel):
    id: int
    name: str
    github_url: HttpUrl
    language: str

    ingestion_status: str
    ingestion_error: str | None
    scanned_files: int
    parsed_files: int
    total_chunks: int
    indexed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)



class AnalysisSummary(BaseModel):
    total_functions: int
    total_classes: int
    total_calls: int
    resolved_calls: int
    unresolved_calls: int
    resolution_rate: float
    total_files: int
    total_dependencies: int
    unresolved_imports: int
    call_graph_nodes: int
    call_graph_edges: int


class DependencyNode(BaseModel):
    id: str
    module: str
    type: str



class ImportedName(BaseModel):
    name: str
    alias: str | None = None


class DependencyEdge(BaseModel):
    source: str
    target: str
    source_module: str
    target_module: str
    import_type: str
    imported_names: list[ImportedName]
    line: int



class DependencyGraph(BaseModel):
    nodes: list[DependencyNode]
    edges: list[DependencyEdge]
    unresolved_imports: list[dict[str, Any]]


class CallGraph(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


class CodebaseAnalysisResponse(BaseModel):
    summary: AnalysisSummary
    dependency_graph: DependencyGraph
    call_graph: CallGraph
    analysis: dict[str, Any]
    diagnostics: dict[str, Any]


class FileDependent(BaseModel):
    file: str
    line: int


class FileImpactResponse(BaseModel):
    target_file: str
    direct_dependents: list[FileDependent]
    all_dependents: list[str]


class FunctionCaller(BaseModel):
    function_id: str
    name: str
    file_path: str
    line: int | None = None
    distance: int | None = None


class FunctionImpactResponse(BaseModel):
    target_function: str
    direct_callers: list[FunctionCaller]
    all_callers: list[FunctionCaller]
