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
    if (!getToken()) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    api
      .me()
      .then((fresh) => {
        if (cancelled) return;
        setUser(fresh);
        const token = getToken();
        if (token) storeSession(token, fresh);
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

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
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
