import unittest
from unittest.mock import patch

from fastapi import HTTPException

from apicms.repository.analyticsrepository import AnalyticsRepository
from apicms.repository.blogrepository import BlogRepository
from apicms.service.analyticsservice import AnalyticsService


class AnalyticsServiceTests(unittest.TestCase):
    @patch.object(
        AnalyticsRepository,
        "get_article_views",
        return_value=[
            {
                "id": 5,
                "title": "Artículo",
                "category": "Python",
                "views": 4,
                "previous_views": 2,
            }
        ],
    )
    @patch.object(
        AnalyticsRepository,
        "get_daily_views",
        return_value={},
    )
    def test_dashboard_returns_zero_filled_daily_series(
        self, _daily_views, _article_views
    ):
        dashboard = AnalyticsService.get_dashboard("1w")

        self.assertEqual(dashboard.total_views, 4)
        self.assertEqual(dashboard.previous_views, 2)
        self.assertIn(len(dashboard.daily_views), (7, 8))
        self.assertTrue(all(item.views == 0 for item in dashboard.daily_views))

    @patch.object(BlogRepository, "get_by_id", return_value=None)
    def test_view_event_rejects_unknown_blog(self, _get_blog):
        with self.assertRaises(HTTPException) as error:
            AnalyticsService.record_view(999)

        self.assertEqual(error.exception.status_code, 404)

    def test_dashboard_rejects_unknown_period(self):
        with self.assertRaises(HTTPException) as error:
            AnalyticsService.get_dashboard("forever")

        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
