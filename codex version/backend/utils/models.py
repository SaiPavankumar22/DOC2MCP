from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProcessRequest(BaseModel):
    url: HttpUrl
    depth: int = Field(default=2, ge=0, le=5)
    max_pages: int = Field(default=20, ge=1, le=100)
    firecrawl_api_key: str | None = Field(default=None, min_length=1)


class DownloadLinks(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    json_url: str = Field(alias="json")
    mcp_server: str


class ProcessResponse(BaseModel):
    status: str
    pages_scraped: int
    apis_extracted: int
    download_links: DownloadLinks
