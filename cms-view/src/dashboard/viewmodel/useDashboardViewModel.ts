import { useCallback, useEffect, useMemo, useState } from 'react';
import type { AnalyticsDashboard } from '@dashboard/model/analytics.model';
import type { PeriodKey } from '@dashboard/model/dashboard.model';
import { dashboardApiService } from '@dashboard/service/dashboard-api.service';
import { LOGIN_URL } from '@core/service/auth.service';
import { ApiRequestError } from '@shared/service/api-client.service';

export function useDashboardViewModel(onNotify: (text: string) => void) {
  const [selectedPeriod, setSelectedPeriod] = useState<PeriodKey>('1w');
  const [searchQuery, setSearchQuery] = useState('');
  const [rankingLimit, setRankingLimit] = useState(10);
  const [data, setData] = useState<AnalyticsDashboard | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = useCallback(async () => {
    setIsLoading(true);
    setError('');
    try {
      const result = await dashboardApiService.fetchAnalytics(selectedPeriod);
      setData(result);
    } catch (requestError) {
      if (
        requestError instanceof ApiRequestError &&
        (requestError.status === 401 || requestError.status === 403)
      ) {
        window.location.replace(LOGIN_URL);
        return;
      }
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'No se pudieron cargar las analíticas.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [selectedPeriod]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const periodInfo = useMemo(
    () => ({
      '1d': 'Últimas 24 horas',
      '1w': 'Últimos 7 días',
      '2w': 'Últimos 14 días',
      '1m': 'Últimos 30 días',
      '3m': 'Últimos 90 días',
      '1y': 'Últimos 365 días',
    })[selectedPeriod],
    [selectedPeriod],
  );

  const rankingRows = useMemo(() => {
    if (!data) return [];
    const query = searchQuery.trim().toLowerCase();
    return data.top_articles
      .filter(
        (article) =>
          !query ||
          article.title.toLowerCase().includes(query) ||
          article.category.toLowerCase().includes(query),
      )
      .slice(0, rankingLimit);
  }, [data, searchQuery, rankingLimit]);

  const exportCsv = useCallback(() => {
    if (!data) return;
    dashboardApiService.downloadCsv(data);
    onNotify('Reporte CSV exportado');
  }, [data, onNotify]);

  return {
    selectedPeriod,
    setSelectedPeriod,
    searchQuery,
    setSearchQuery,
    rankingLimit,
    setRankingLimit,
    data,
    isLoading,
    error,
    periodInfo,
    rankingRows,
    exportCsv,
    retry: loadAnalytics,
  };
}
