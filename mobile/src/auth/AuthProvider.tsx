// Who is signed in. Signing in is optional: without an account the learner is a guest ("Mehmon").
import type { User } from '@supabase/supabase-js';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

import { signInWithGoogle } from './google';
import { supabase } from './supabase';

export type Account = { id: string; name: string; firstName: string; email: string; photo?: string };

type Ctx = {
  account: Account | null;
  /** false until the Supabase values are set in mobile/.env */
  available: boolean;
  busy: boolean;
  error: boolean;
  signIn: () => Promise<void>;
  signOut: () => Promise<void>;
  /** Deletes the account on the server for good; true when it worked. */
  deleteAccount: () => Promise<boolean>;
};

const AuthContext = createContext<Ctx | null>(null);

function toAccount(u: User): Account {
  const m = u.user_metadata ?? {};
  const email = u.email ?? '';
  const name = String(m.full_name || m.name || email.split('@')[0]);
  return { id: u.id, name, firstName: String(m.given_name || name.split(' ')[0]), email, photo: m.avatar_url || m.picture };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!supabase) return;
    // Fires at start with the saved session, then on every sign-in and sign-out.
    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      setAccount(session ? toAccount(session.user) : null);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  const signIn = useCallback(async () => {
    setBusy(true);
    setError(false);
    try {
      await signInWithGoogle();
    } catch (e) {
      console.warn('Google sign-in failed', e);
      setError(true);
    } finally {
      setBusy(false);
    }
  }, []);

  const signOut = useCallback(async () => {
    // "local": only this phone, and it works without internet. Learning progress stays on the phone.
    await supabase?.auth.signOut({ scope: 'local' });
  }, []);

  const deleteAccount = useCallback(async () => {
    if (!supabase) return false;
    const { error: failed } = await supabase.rpc('delete_account'); // supabase/delete_account.sql
    if (failed) {
      console.warn('Account deletion failed', failed);
      return false;
    }
    await supabase.auth.signOut({ scope: 'local' });
    return true;
  }, []);

  const value = useMemo(
    () => ({ account, available: !!supabase, busy, error, signIn, signOut, deleteAccount }),
    [account, busy, error, signIn, signOut, deleteAccount],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Ctx {
  const c = useContext(AuthContext);
  if (!c) throw new Error('useAuth outside AuthProvider');
  return c;
}
