const ACCESS_KEY = 'mtns_access_token';
const REFRESH_KEY = 'mtns_refresh_token';

function notifyTokenChange() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event('mtns:tokens-updated'));
  }
}

export const tokens = {
  getAccess: () => localStorage.getItem(ACCESS_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_KEY),
  set: (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
    notifyTokenChange();
  },
  clear: () => {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    notifyTokenChange();
  },
  isAuthenticated: () => !!localStorage.getItem(ACCESS_KEY),
};
