from pydantic import BaseModel, Field


class GitHubImportRequest(BaseModel):
    repository_url: str = Field(min_length=1, max_length=240)


class GitHubCommitResponse(BaseModel):
    sha: str
    subject: str
    authored_at: str


class GitHubImportResponse(BaseModel):
    repository: str
    source_url: str
    reused: bool
    commits: list[GitHubCommitResponse]


class GitHubCommitsResponse(BaseModel):
    repository: str
    commits: list[GitHubCommitResponse]
