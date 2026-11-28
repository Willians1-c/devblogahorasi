from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from apicms.models.analytics_model import (
    AnalyticsDashboardResponse,
    ArticleViewCount,
    DailyViewCount,
)
from apicms.repository.analyticsrepository import AnalyticsRepository
from apicms.repository.blogrepository import BlogRepository

PERIOD_DAYS = {
    "1d": 1,
    "1w": 7,
    "2w": 14,
    "1m": 30,
    "3m": 90,
    "1y": 365,
}


class AnalyticsService:
    @staticmethod
    def record_view(blog_id: int) -> None:
        if not BlogRepository.get_by_id(blog_id):
            raise HTTPException(status_code=404, detail="Blog no encontrado.")
        AnalyticsRepository.record_view(blog_id)

    @staticmethod
    def get_dashboard(period: str) -> AnalyticsDashboardResponse:
        days = PERIOD_DAYS.get(period)
        if days is None:
            raise HTTPException(
                status_code=422,
                detail=f"Periodo inválido. Usa: {', '.join(PERIOD_DAYS)}.",
            )

        end = datetime.now(timezone.utc).replace(tzinfo=None)
        current_start = end - timedelta(days=days)
        previous_start = current_start - timedelta(days=days)
        daily_counts = AnalyticsRepository.get_daily_views(current_start, end)
        article_rows = AnalyticsRepository.get_article_views(
            current_start, previous_start, end
        )

        daily_views = []
        number_of_days = (end.date() - current_start.date()).days + 1
        for offset in range(number_of_days - 1, -1, -1):
            day = (end.date() - timedelta(days=offset)).isoformat()
            daily_views.append(
                DailyViewCount(date=day, views=daily_counts.get(day, 0))
            )

        articles = [
            ArticleViewCount(
                id=row["id"],
                title=row["title"],
                category=row["category"],
                views=row["views"],
                previous_views=row["previous_views"],
            )
            for row in article_rows
        ]
        total_views = sum(article.views for article in articles)
        previous_views = sum(article.previous_views for article in articles)

        return AnalyticsDashboardResponse(
            period=period,
            total_views=total_views,
            previous_views=previous_views,
            total_articles=len(articles),
            daily_views=daily_views,
            top_articles=articles,
        )
