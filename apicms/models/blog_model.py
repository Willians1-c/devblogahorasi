from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel


BlogStatus = Literal["draft", "review", "published"]


class BlogBase(BaseModel):
    title: str
    category: str
    image_url: Optional[str] = None
    description: str
    slug: Optional[str] = None
    content_json: Optional[Dict[str, Any]] = None
    status: BlogStatus = "published"


class BlogCreate(BlogBase):
    pass


class BlogUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    description: Optional[str] = None
    slug: Optional[str] = None
    content_json: Optional[Dict[str, Any]] = None
    status: Optional[BlogStatus] = None


class BlogResponse(BlogBase):
    id: int
    slug: str
    created_at: str
    static_url: Optional[str] = None
    static_generation_error: Optional[str] = None


class StatsResponse(BaseModel):
    total_blogs: int
    pending_comments: int