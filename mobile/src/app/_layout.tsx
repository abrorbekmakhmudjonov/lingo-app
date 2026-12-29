import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

import { AuthProvider } from '@/auth/AuthProvider';
import { C } from '@/components/ui';
import { ProgressProvider } from '@/course/progress';

export default function RootLayout() {
  return (
    <AuthProvider>
      <ProgressProvider>
        <StatusBar style="dark" />
        <Stack
          screenOptions={{
            headerStyle: { backgroundColor: C.page },
            headerShadowVisible: false,
            headerTintColor: C.teal,
            headerTitleStyle: { color: C.ink, fontWeight: '800' },
            contentStyle: { backgroundColor: C.page },
          }}
        >
          {/* The four tab screens draw their own title and bottom bar; switching tabs has no slide. */}
          {['index', 'vocabulary', 'learn', 'profile'].map((name) => (
            <Stack.Screen key={name} name={name} options={{ headerShown: false, animation: 'none', title: 'Nemis tili' }} />
          ))}
          {['vocab/[level]', 'learn/[level]', 'stats', 'auth'].map((name) => (
            <Stack.Screen key={name} name={name} options={{ headerShown: false }} />
          ))}
        </Stack>
      </ProgressProvider>
    </AuthProvider>
  );
}
