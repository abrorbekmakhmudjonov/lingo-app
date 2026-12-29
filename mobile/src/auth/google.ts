// Google sign-in: opens Google's page, comes back to /auth with a one-time code, swaps it for a session.
import * as Linking from 'expo-linking';
import * as WebBrowser from 'expo-web-browser';
import { getBundleOrigin } from 'expo/internal/bundle-origin';
import { Platform } from 'react-native';

import { supabase } from './supabase';

const exchanges = new Map<string, Promise<void>>();

/** Swaps the code for a session. On Android both the browser and the router deliver it, so it runs once per code. */
export function finishSignIn(code: string): Promise<void> {
  let p = exchanges.get(code);
  if (!p) {
    p = (async () => {
      if (!supabase) throw new Error('Supabase is not configured');
      const { error } = await supabase.auth.exchangeCodeForSession(code);
      if (error) throw error;
    })();
    exchanges.set(code, p);
  }
  return p;
}

/**
 * Where Google sends the learner back to, set by EXPO_PUBLIC_AUTH_RETURN_URL (.env, or eas.json for builds):
 * - "expo": testing in Expo Go. Its address changes at every start, so it is taken from the server the app came from.
 * - any full address, e.g. nemistili://auth: used as it is. It must also be allowed in Supabase (URL Configuration).
 * - empty: the address Expo works out itself. The web version always returns to its own site.
 */
function returnAddress(): string {
  const setting = process.env.EXPO_PUBLIC_AUTH_RETURN_URL?.trim();
  if (Platform.OS === 'web' || !setting) return Linking.createURL('auth');
  if (setting !== 'expo') return setting;
  const origin = getBundleOrigin();
  return origin ? `${origin.replace(/^http/, 'exp')}/--/auth` : Linking.createURL('auth');
}

/** Resolves true when signed in, false when the learner closed the Google page. */
export async function signInWithGoogle(): Promise<boolean> {
  if (!supabase) throw new Error('Supabase is not configured');
  const web = Platform.OS === 'web';
  const redirectTo = returnAddress();
  if (__DEV__) console.log('Sign-in returns to', redirectTo);
  const { data, error } = await supabase.auth.signInWithOAuth({
    provider: 'google',
    options: { redirectTo, skipBrowserRedirect: !web, queryParams: { prompt: 'select_account' } },
  });
  if (error) throw error;
  if (web) return false; // the page itself goes to Google and returns to /auth

  const result = await WebBrowser.openAuthSessionAsync(data.url, redirectTo);
  if (result.type !== 'success') return false;
  const { queryParams } = Linking.parse(result.url);
  if (queryParams?.error === 'access_denied') return false;
  if (typeof queryParams?.code !== 'string') throw new Error(String(queryParams?.error_description ?? 'No code returned'));
  await finishSignIn(queryParams.code);
  return true;
}
