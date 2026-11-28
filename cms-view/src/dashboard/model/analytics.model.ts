import type { PeriodKey } from '@dashboard/model/dashboard.model';

export interface DailyViewCount {
  date: string;
  views: number;
}

export interface ArticleViewCount {
  id: number;
  title: string;
  category: string;
  views: number;
  previous_views: number;
}

export interface AnalyticsDashboard {
  period: PeriodKey;
  total_views: number;
  previous_views: number;
  total_articles: number;
  daily_views: DailyViewCount[];
  top_articles: ArticleViewCount[];
}
