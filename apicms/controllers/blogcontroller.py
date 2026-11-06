from typing import List, Optional
from fastapi import APIRouter, Header

from apicms.models.blog_model import (
    BlogCreate,
    BlogResponse,
    BlogUpdate,
    StatsResponse,
)
from apicms.service.blogservice import BlogService

router = APIRouter(prefix="/api/v1", tags=["Blogs"])


@router.get("/blogs", response_model=List[BlogResponse])
def get_blogs(category: Optional[str] = None):
    return BlogService.get_all_blogs(category)


@router.get("/blogs/{blog_id}", response_model=BlogResponse)
def get_blog_by_id(blog_id: int):
    return BlogService.get_blog_by_id(blog_id)


@router.post("/blogs", response_model=BlogResponse, status_code=201)
def create_blog(blog: BlogCreate, authorization: Optional[str] = Header(None)):
    return BlogService.create_blog(blog, authorization)


@router.put("/blogs/{blog_id}", response_model=BlogResponse)
def update_blog(
    blog_id: int,
    blog_data: BlogUpdate,
    authorization: Optional[str] = Header(None),
):
    return BlogService.update_blog(blog_id, blog_data, authorization)


@router.post("/blogs/{blog_id}/publish", response_model=BlogResponse)
def publish_blog(blog_id: int, authorization: Optional[str] = Header(None)):
    return BlogService.publish_blog(blog_id, authorization)


@router.delete("/blogs/{blog_id}")
def delete_blog(blog_id: int, authorization: Optional[str] = Header(None)):
    return BlogService.delete_blog(blog_id, authorization)


@router.get("/stats", response_model=StatsResponse)
def get_stats():
    return BlogService.get_stats()