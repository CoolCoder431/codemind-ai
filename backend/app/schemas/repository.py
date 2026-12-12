from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class RepositoryCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    github_url: HttpUrl


class RepositoryResponse(BaseModel):
    id: int
    name: str
    github_url: HttpUrl
    language: str

    model_config = ConfigDict(from_attributes=True)
