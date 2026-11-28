from typing import List

from pydantic import BaseModel, Field


class PageViewCreate(BaseModel):
    blog_id: int = Field(gt=0)


class DailyViewCount(BaseModel):
    date: str
    views: int


class ArticleViewCount(BaseModel):
    id: int
    title: str
    category: str
    views: int
    previous_views: int


class AnalyticsDashboardResponse(BaseModel):
    period: str
    total_views: int
    previous_views: int
    total_articles: int
    daily_views: List[DailyViewCount]
    top_articles: List[ArticleViewCount]
