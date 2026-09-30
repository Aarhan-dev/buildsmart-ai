import React, { createContext, useContext, useState, useEffect } from 'react';
import { User } from '../types';
import api from '../services/api';

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, pass: string) => Promise<void>;
  switchRoleDemo: (role: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    try {
      const saved = localStorage.getItem('buildsmart_current_user') || localStorage.getItem('buildsmart_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('buildsmart_token'));
  const [loading, setLoading] = useState(false);

  const login = async (email: string, pass: string) => {
    setLoading(true);
    try {
      const res = await api.post('/auth/login', { email: email.trim().toLowerCase(), password: pass });
      const { access_token, user } = res.data;
      setToken(access_token);
      setUser(user);
      localStorage.setItem('buildsmart_token', access_token);
      localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
      localStorage.setItem('buildsmart_user', JSON.stringify(user));
    } finally {
      setLoading(false);
    }
  };

  const switchRoleDemo = async (role: string) => {
    const emailMap: Record<string, string> = {
      builder: 'builder@buildsmart.ai',
      pm: 'pm@buildsmart.ai',
      site_engineer: 'engineer@buildsmart.ai',
      contractor: 'contractor@buildsmart.ai',
      worker: 'worker@buildsmart.ai',
      admin: 'admin@buildsmart.ai',
    };
    const passMap: Record<string, string> = {
      builder: 'builder123',
      pm: 'pm123',
      site_engineer: 'engineer123',
      contractor: 'contractor123',
      worker: 'worker123',
      admin: 'admin123',
    };
    const targetEmail = emailMap[role] || 'builder@buildsmart.ai';
    const targetPass = passMap[role] || 'builder123';
    await login(targetEmail, targetPass);
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('buildsmart_token');
    localStorage.removeItem('buildsmart_current_user');
    localStorage.removeItem('buildsmart_user');
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, switchRoleDemo, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
};
