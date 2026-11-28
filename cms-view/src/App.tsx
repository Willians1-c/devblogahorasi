import { useCallback, useEffect, useState } from 'react';
import { useCoreViewModel } from '@core/viewmodel/useCoreViewModel';
import { authService, LOGIN_URL } from '@core/service/auth.service';
import { AppShell } from '@core/view/AppShell';
import { DashboardView } from '@dashboard/view/DashboardView';
import { EditorView } from '@editor/view/EditorView';
import { TemplatesView } from '@templates/view/TemplatesView';
import { ApiRequestError } from '@shared/service/api-client.service';

export function App() {
  const core = useCoreViewModel();
  const notify = core.notify;
  const [authStatus, setAuthStatus] = useState<'checking' | 'ready' | 'error'>(
    'checking',
  );
  const [authError, setAuthError] = useState('');

  useEffect(() => {
    authService
      .currentUser()
      .then(() => setAuthStatus('ready'))
      .catch((error: unknown) => {
        if (
          error instanceof ApiRequestError &&
          (error.status === 401 || error.status === 403)
        ) {
          window.location.replace(LOGIN_URL);
          return;
        }
        setAuthError(
          error instanceof Error ? error.message : 'No se pudo verificar la sesión.',
        );
        setAuthStatus('error');
      });
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
      window.location.replace(LOGIN_URL);
    } catch (error) {
      notify(
        error instanceof Error ? error.message : 'No se pudo cerrar la sesión.',
      );
    }
  }, [notify]);

  if (authStatus !== 'ready') {
    return (
      <main className="auth-loading" role="status">
        {authStatus === 'checking' ? (
          <p>Verificando acceso de administrador…</p>
        ) : (
          <>
            <p>No se pudo verificar el acceso: {authError}</p>
            <button type="button" onClick={() => window.location.reload()}>
              Reintentar
            </button>
          </>
        )}
      </main>
    );
  }

  return (
    <AppShell
      activeModule={core.activeModule}
      theme={core.theme}
      navCollapsed={core.navCollapsed}
      toasts={core.toasts}
      onNavigate={core.navigateTo}
      onToggleTheme={core.toggleTheme}
      onToggleNavCollapsed={core.toggleNavCollapsed}
      onLogout={logout}
    >
      {core.activeModule === 'dashboard' ? (
        <DashboardView
          onToggleTheme={core.toggleTheme}
          onNotify={core.notify}
        />
      ) : core.activeModule === 'templates' ? (
        <TemplatesView
          onOpenEditor={() => core.navigateTo('editor')}
          onToggleTheme={core.toggleTheme}
          onNotify={core.notify}
        />
      ) : (
        <EditorView
          onToggleTheme={core.toggleTheme}
          onNotify={core.notify}
        />
      )}
    </AppShell>
  );
}

export default App;
