import { apiRequest } from '@shared/service/api-client.service';
import type { PeriodKey } from '@dashboard/model/dashboard.model';
import type { AnalyticsDashboard } from '@dashboard/model/analytics.model';
import { sharedUtilsService } from '@shared/service/shared-utils.service';

export const ANALYTICS_PERIODS: {
  key: PeriodKey;
  shortLabel: string;
  label: string;
}[] = [
  { key: '1d', shortLabel: '1 día', label: 'Últimas 24 horas' },
  { key: '1w', shortLabel: '1 semana', label: 'Últimos 7 días' },
  { key: '2w', shortLabel: '2 semanas', label: 'Últimos 14 días' },
  { key: '1m', shortLabel: '1 mes', label: 'Últimos 30 días' },
  { key: '3m', shortLabel: '3 meses', label: 'Últimos 90 días' },
  { key: '1y', shortLabel: '1 año', label: 'Últimos 365 días' },
];

export const dashboardApiService = {
  fetchAnalytics(period: PeriodKey): Promise<AnalyticsDashboard> {
    return apiRequest<AnalyticsDashboard>(
      `/analytics/dashboard?period=${encodeURIComponent(period)}`,
    );
  },

  buildCsvReport(data: AnalyticsDashboard): string {
    const header = ['Articulo', 'Categoria', 'Vistas', 'Vistas periodo anterior'];
    const rows = data.top_articles.map((article) => [
      `"${article.title.replace(/"/g, '""')}"`,
      `"${article.category.replace(/"/g, '""')}"`,
      article.views,
      article.previous_views,
    ]);
    return [header.join(','), ...rows.map((row) => row.join(','))].join('\n');
  },

  downloadCsv(data: AnalyticsDashboard): void {
    sharedUtilsService.downloadFile(
      this.buildCsvReport(data),
      `dashboard-${data.period}.csv`,
      'text/csv;charset=utf-8',
    );
  },
};
