from fastapi import APIRouter, Depends, Response, status

from apicms.dependencies import require_admin
from apicms.models.analytics_model import (
    AnalyticsDashboardResponse,
    PageViewCreate,
)
from apicms.service.analyticsservice import AnalyticsService

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.post("/views", status_code=status.HTTP_204_NO_CONTENT)
def record_view(payload: PageViewCreate):
    AnalyticsService.record_view(payload.blog_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/dashboard", response_model=AnalyticsDashboardResponse)
def get_dashboard(
    period: str = "1w",
    _user: dict = Depends(require_admin),
):
    return AnalyticsService.get_dashboard(period)
