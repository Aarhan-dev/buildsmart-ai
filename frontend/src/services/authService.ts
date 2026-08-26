import { User } from '../types';

// Simple hash for local demo - in production Supabase Auth handles this
async function hashPassword(password: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(password + 'buildsmart_salt_2024');
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
}

// User registry stores all registered users with their hashed passwords
function getUserRegistry(): Record<string, { user: User; passwordHash: string }> {
  try {
    const raw = localStorage.getItem('buildsmart_user_registry');
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function saveUserRegistry(registry: Record<string, { user: User; passwordHash: string }>) {
  localStorage.setItem('buildsmart_user_registry', JSON.stringify(registry));
}

export const authService = {
  async signUp(email: string, password: string, fullName: string) {
    const normalizedEmail = email.toLowerCase().trim();
    const registry = getUserRegistry();

    // Check if user already exists
    if (registry[normalizedEmail]) {
      throw new Error('An account with this email already exists. Please sign in instead.');
    }

    const passwordHash = await hashPassword(password);
    const userId = `usr_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;

    const user: User = {
      id: userId,
      email: normalizedEmail,
      full_name: fullName.trim(),
      role: 'builder',
      is_active: true,
      created_at: new Date().toISOString()
    };

    // Register the user
    registry[normalizedEmail] = { user, passwordHash };
    saveUserRegistry(registry);

    // Set as current user
    localStorage.setItem('buildsmart_current_user', JSON.stringify(user));
    localStorage.setItem('buildsmart_token', `token_${userId}`);

    // Do NOT copy any existing data - new user gets completely fresh empty state
    // Data is keyed by user ID, so their localStorage namespace is brand new

    return { user };
  },

  async signIn(email: string, password: string) {
    const normalizedEmail = email.toLowerCase().trim();
    const registry = getUserRegistry();

    const entry = registry[normalizedEmail];
    if (!entry) {
      throw new Error('No account found with this email. Please sign up first.');
    }

    const passwordHash = await hashPassword(password);
    if (entry.passwordHash !== passwordHash) {
      throw new Error('Incorrect password. Please try again.');
    }

    // Set as current user - their data will be loaded from user-keyed storage
    localStorage.setItem('buildsmart_current_user', JSON.stringify(entry.user));
    localStorage.setItem('buildsmart_token', `token_${entry.user.id}`);

    return { user: entry.user };
  },

  async signOut() {
    localStorage.removeItem('buildsmart_current_user');
    localStorage.removeItem('buildsmart_token');
  },

  getCurrentUser(): User | null {
    try {
      const raw = localStorage.getItem('buildsmart_current_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  updateProfile(updates: Partial<User>) {
    const current = this.getCurrentUser();
    if (!current) return null;
    const updated = { ...current, ...updates };
    localStorage.setItem('buildsmart_current_user', JSON.stringify(updated));

    // Also update in registry
    const registry = getUserRegistry();
    if (registry[current.email]) {
      registry[current.email].user = updated;
      saveUserRegistry(registry);
    }
    return updated;
  }
};
