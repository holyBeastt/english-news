"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { AuthTokenResponse, User } from "@/lib/types";
import { fetchCurrentUser } from "@/services/api";
import {
  clearSession,
  getStoredAccessToken,
  getStoredUser,
  persistSession,
  persistUser,
} from "@/services/auth-storage";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  setAuthSession: (auth: AuthTokenResponse) => void;
  refreshUser: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = getStoredAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await fetchCurrentUser();
      persistUser(me);
      setUser(me);
    } catch {
      clearSession();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    const token = getStoredAccessToken();
    const cached = getStoredUser();
    if (!token) {
      Promise.resolve().then(() => {
        if (!cancelled) {
          setUser(null);
          setLoading(false);
        }
      });
      return () => {
        cancelled = true;
      };
    }

    fetchCurrentUser()
      .then((me) => {
        if (cancelled) return;
        persistUser(me);
        setUser(me);
      })
      .catch(() => {
        if (cancelled) return;
        if (cached) {
          clearSession();
        }
        setUser(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const setAuthSession = useCallback((auth: AuthTokenResponse) => {
    persistSession(auth);
    setUser(auth.user);
    setLoading(false);
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, setAuthSession, refreshUser, logout }),
    [user, loading, setAuthSession, refreshUser, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
