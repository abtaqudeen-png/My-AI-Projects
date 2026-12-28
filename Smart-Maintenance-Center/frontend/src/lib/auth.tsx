import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { useNavigate } from 'react-router-dom';
import {
  TOKEN_KEY,
  USER_KEY,
  api,
  clearSession,
  getStoredUser,
  getToken,
  setUnauthorizedHandler,
  storeSession,
} from './api';
import type { Role, User } from './types';

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string, role: Role) => Promise<User>;
  logout: () => void;
  updateUser: (user: User) => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => getStoredUser());
  const [loading, setLoading] = useState<boolean>(() => Boolean(getToken()));
  const navigate = useNavigate();
  const navigateRef = useRef(navigate);
  navigateRef.current = navigate;

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
      navigateRef.current('/login', { replace: true });
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    const tokenAtStart = getToken();
    if (!tokenAtStart) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    api
      .me()
      .then((fresh) => {
        // Ignore a late answer if the account changed meanwhile;
        // writing it back would resurrect the previous session.
        if (cancelled || getToken() !== tokenAtStart) return;
        setUser(fresh);
        storeSession(tokenAtStart, fresh);
      })
      .catch(() => {
        // 401 is handled globally (session cleared + redirect to login).
        // For a network failure keep the stored user so the UI can retry.
        if (!cancelled && !getToken()) setUser(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Keep every tab on the same account: signing in as admin in one tab
  // while another still shows the customer UI used to send admin-token
  // requests from customer screens (403s / apparent session loss).
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== TOKEN_KEY && event.key !== USER_KEY) return;
      const stored = getStoredUser();
      setUser(stored);
      setLoading(false);
      if (!stored) {
        navigateRef.current('/login', { replace: true });
      } else if (!window.location.pathname.startsWith(homePathForRole(stored.role))) {
        navigateRef.current(homePathForRole(stored.role), { replace: true });
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  const login = useCallback(
    async (username: string, password: string, role: Role): Promise<User> => {
      const result = await api.login(username, password, role);
      storeSession(result.access_token, result.user);
      setUser(result.user);
      return result.user;
    },
    [],
  );

  const logout = useCallback(() => {
    clearSession();
    setUser(null);
    navigateRef.current('/login', { replace: true });
  }, []);

  const updateUser = useCallback((fresh: User) => {
    const token = getToken();
    if (token) storeSession(token, fresh);
    setUser(fresh);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside AuthProvider');
  return context;
}

export function homePathForRole(role: Role): string {
  return role === 'admin'
    ? '/admin'
    : role === 'technician'
      ? '/technician'
      : '/customer';
}
