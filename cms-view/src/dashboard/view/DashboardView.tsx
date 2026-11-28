import '@dashboard/view/dashboard.css';
import { ANALYTICS_PERIODS } from '@dashboard/service/dashboard-api.service';
import { useDashboardViewModel } from '@dashboard/viewmodel/useDashboardViewModel';
import { IconChartBar, IconThemeContrast } from '@shared/view/SvgIcons';
import { sharedUtilsService } from '@shared/service/shared-utils.service';

interface DashboardViewProps {
  onToggleTheme: () => void;
  onNotify: (text: string) => void;
}

export function DashboardView({
  onToggleTheme,
  onNotify,
}: DashboardViewProps) {
  const vm = useDashboardViewModel(onNotify);
  const data = vm.data;
  const maxDailyViews = Math.max(
    1,
    ...(data?.daily_views.map((item) => item.views) || []),
  );
  const change =
    data && data.previous_views > 0
      ? ((data.total_views - data.previous_views) / data.previous_views) * 100
      : null;

  return (
    <>
      <header className="topbar">
        <div className="topbar-left">
          <div className="brand">
            <div className="brand-icon"><IconChartBar size={15} /></div>
            <span>WDB Analytics</span>
          </div>
        </div>
        <div className="topbar-right">
          <button
            type="button"
            className="btn btn-icon"
            data-tooltip="Alterna entre tema claro y oscuro"
            onClick={onToggleTheme}
          >
            <IconThemeContrast size={15} />
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={!data}
            onClick={vm.exportCsv}
          >
            Exportar CSV
          </button>
        </div>
      </header>

      <main className="dashboard-container">
        <section className="filter-bar">
          <div className="period-group">
            <span className="filter-title">Periodo:</span>
            <div className="period-pills">
              {ANALYTICS_PERIODS.map((period) => (
                <button
                  key={period.key}
                  type="button"
                  className={`period-pill ${vm.selectedPeriod === period.key ? 'active' : ''}`}
                  onClick={() => vm.setSelectedPeriod(period.key)}
                >
                  {period.shortLabel}
                </button>
              ))}
            </div>
          </div>
          <div className="period-meta">
            <span>
              Datos reales · <strong>{vm.periodInfo}</strong>
            </span>
          </div>
        </section>

        {vm.error && (
          <div className="analytics-error" role="alert">
            <span>{vm.error}</span>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => void vm.retry()}>
              Reintentar
            </button>
          </div>
        )}

        {vm.isLoading && <p className="analytics-state">Cargando analíticas…</p>}

        {!vm.isLoading && data && (
          <>
            <section className="analytics-summary-grid" aria-label="Resumen de visitas">
              <article className="card analytics-summary-card">
                <span className="analytics-summary-label">Vistas en el periodo</span>
                <strong>{sharedUtilsService.formatNumber(data.total_views)}</strong>
                <span className="analytics-summary-note">{vm.periodInfo}</span>
              </article>
              <article className="card analytics-summary-card">
                <span className="analytics-summary-label">Artículos registrados</span>
                <strong>{sharedUtilsService.formatNumber(data.total_articles)}</strong>
                <span className="analytics-summary-note">Con o sin vistas en el periodo</span>
              </article>
              <article className="card analytics-summary-card">
                <span className="analytics-summary-label">Periodo anterior</span>
                <strong>{sharedUtilsService.formatNumber(data.previous_views)}</strong>
                <span className="analytics-summary-note">
                  {change === null
                    ? 'Aún no hay periodo anterior para comparar'
                    : `${change >= 0 ? '+' : ''}${change.toFixed(1)}% frente al periodo anterior`}
                </span>
              </article>
            </section>

            <section className="analytics-panels">
              <article className="card analytics-panel">
                <div className="card-header">
                  <div>
                    <h2 className="card-title">Vistas por día</h2>
                    <p className="card-subtitle">{vm.periodInfo}</p>
                  </div>
                </div>
                {data.daily_views.length > 0 ? (
                  <div className="daily-views-chart">
                    {data.daily_views.map((item) => (
                      <div className="daily-views-column" key={item.date}>
                        <span className="daily-views-count">
                          {sharedUtilsService.formatNumber(item.views)}
                        </span>
                        <div className="daily-views-track">
                          <div
                            className="daily-views-bar"
                            style={{
                              height: item.views
                                ? `${Math.max(3, (item.views / maxDailyViews) * 100)}%`
                                : '0%',
                            }}
                          />
                        </div>
                        <span className="daily-views-date">
                          {new Date(`${item.date}T00:00:00`).toLocaleDateString('es-MX', {
                            day: 'numeric',
                            month: 'short',
                          })}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="analytics-state">No hay vistas registradas en este periodo.</p>
                )}
              </article>

              <article className="card analytics-panel analytics-ranking-panel">
                <div className="card-header">
                  <div>
                    <h2 className="card-title">Artículos más vistos</h2>
                    <p className="card-subtitle">{vm.rankingRows.length} artículos mostrados</p>
                  </div>
                  <div className="ranking-controls">
                    <input
                      type="search"
                      className="search-input"
                      placeholder="Buscar artículo..."
                      value={vm.searchQuery}
                      onChange={(event) => vm.setSearchQuery(event.target.value)}
                    />
                    <select
                      className="control-select"
                      value={vm.rankingLimit}
                      onChange={(event) => vm.setRankingLimit(Number(event.target.value))}
                      aria-label="Cantidad de artículos"
                    >
                      <option value={5}>Top 5</option>
                      <option value={10}>Top 10</option>
                      <option value={20}>Top 20</option>
                    </select>
                  </div>
                </div>
                <div className="table-wrap">
                  <table className="ranking-table">
                    <thead>
                      <tr>
                        <th>Artículo</th>
                        <th>Categoría</th>
                        <th>Vistas</th>
                        <th>Periodo anterior</th>
                      </tr>
                    </thead>
                    <tbody>
                      {vm.rankingRows.length === 0 ? (
                        <tr>
                          <td colSpan={4} className="analytics-empty">
                            No hay artículos para mostrar.
                          </td>
                        </tr>
                      ) : (
                        vm.rankingRows.map((article) => (
                          <tr key={article.id}>
                            <td><div className="article-title-cell">{article.title}</div></td>
                            <td>{article.category}</td>
                            <td>{sharedUtilsService.formatNumber(article.views)}</td>
                            <td>{sharedUtilsService.formatNumber(article.previous_views)}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </article>
            </section>
          </>
        )}
      </main>
    </>
  );
}
