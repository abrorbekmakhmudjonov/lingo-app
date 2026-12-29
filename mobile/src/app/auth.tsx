import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Text, View } from 'react-native';

import { finishSignIn } from '@/auth/google';
import { Btn, C, s } from '@/components/ui';

/** Google sends the learner back here with a one-time code; then on to the profile. */
export default function AuthReturn() {
  const { code } = useLocalSearchParams<{ code?: string }>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!code) {
      router.replace('/profile'); // cancelled on Google's page
      return;
    }
    finishSignIn(code)
      .then(() => router.replace('/profile'))
      .catch(() => setFailed(true));
  }, [code]);

  return (
    <View style={{ flex: 1, backgroundColor: C.page, alignItems: 'center', justifyContent: 'center', gap: 16, padding: 24 }}>
      {failed ? (
        <>
          <Text style={[s.p, { textAlign: 'center' }]}>Kirib boʻlmadi. Internetni tekshirib, qayta urinib koʻring.</Text>
          <Btn title="Profilga qaytish" onPress={() => router.replace('/profile')} />
        </>
      ) : (
        <>
          <ActivityIndicator size="large" color={C.teal} />
          <Text style={s.p}>Kirilmoqda…</Text>
        </>
      )}
    </View>
  );
}
