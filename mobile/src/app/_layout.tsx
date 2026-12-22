import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

import { C } from '@/components/ui';
import { ProgressProvider } from '@/course/progress';

export default function RootLayout() {
  return (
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
        <Stack.Screen name="index" options={{ title: 'Nemis tili' }} />
        <Stack.Screen name="vocabulary" options={{ title: 'Lugʻat' }} />
        <Stack.Screen name="education" options={{ title: 'Taʼlim' }} />
      </Stack>
    </ProgressProvider>
  );
}
