import { StrictMode, useState, useMemo, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider, createRouter } from '@tanstack/react-router';
import { QueryClientProvider } from '@tanstack/react-query';

import { routeTree } from './routeTree.gen';
import { queryClient } from './lib/query-client';
import { tokens } from './lib/tokens';
import { api } from './lib/api';
import type { AuthContext } from './lib/auth';

import './index.css';
import { ThemeProvider } from './components/theme-provider';

const router = createRouter({
  routeTree,
  context: {
    queryClient,
    auth: undefined!,
  },
});

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router;
  }
}

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(tokens.isAuthenticated);

  const auth: AuthContext = useMemo(
    () => ({
      isAuthenticated,
      login: (access, refresh) => {
        tokens.set(access, refresh);
        setIsAuthenticated(true);
      },
      logout: () => {
        tokens.clear();
        setIsAuthenticated(false);
      },
    }),
    [isAuthenticated],
  );

  useEffect(() => {
    let disposed = false;

    const syncPublicWebsiteSession = async () => {
      const publicWebUrl = (
        import.meta.env.VITE_PUBLIC_WEB_URL ?? 'http://localhost:3000'
      ).replace(/\/+$/, '');

      // Validate the dashboard session first. The API interceptor
      // automatically refreshes an expired access token if possible.
      if (tokens.getAccess() && tokens.getRefresh()) {
        try {
          await api.get('/auth/profile');
        } catch {
          // The bridge below will receive the current token state.
        }
      }

      if (disposed) return;

      const accessToken = tokens.getAccess();
      const refreshToken = tokens.getRefresh();

      const payload =
        accessToken && refreshToken
          ? {
              access_token: accessToken,
              refresh_token: refreshToken,
            }
          : { action: 'logout' };

      try {
        const response = await fetch(
          publicWebUrl + '/api/auth/session-bridge',
          {
            method: 'POST',
            credentials: 'include',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
          },
        );

        if (!response.ok) {
          console.warn(
            'Public website session sync failed:',
            response.status,
          );
        }
      } catch {
        console.warn('Public website session sync is unavailable.');
      }
    };

    const onTokensUpdated = () => {
      void syncPublicWebsiteSession();
    };

    void syncPublicWebsiteSession();

    window.addEventListener('mtns:tokens-updated', onTokensUpdated);

    return () => {
      disposed = true;
      window.removeEventListener('mtns:tokens-updated', onTokensUpdated);
    };
  }, [isAuthenticated]);

  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} context={{ queryClient, auth }} />
    </QueryClientProvider>
    </ThemeProvider>
  );
}

const root = document.getElementById('root');
if (!root) throw new Error('Root element not found');

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);


