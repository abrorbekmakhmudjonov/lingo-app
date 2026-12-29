import Ionicons from '@expo/vector-icons/Ionicons';
import { Image } from 'expo-image';
import { useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { useAuth } from '@/auth/AuthProvider';
import { ListRow, TabScreen } from '@/components/Shell';
import { C } from '@/components/ui';
import { AUDIO_BASE_URL } from '@/course/audio';

/** docs/web/privacy.html, hosted next to the recordings. */
const PRIVACY_URL = `${AUDIO_BASE_URL}/privacy.html` as const;

const soon = <Text style={{ color: C.muted, fontSize: 12 }}>Tez kunda</Text>;

/** Profile: the Google account (or guest) and settings. */
export default function Profile() {
  const { account, available, signOut } = useAuth();
  return (
    <TabScreen tab="profile" title="Profil sozlamalari">
      <View style={{ alignItems: 'center', gap: 6, marginVertical: 6 }}>
        <View style={{ width: 72, height: 72, borderRadius: 36, overflow: 'hidden', backgroundColor: C.teal, alignItems: 'center', justifyContent: 'center' }}>
          {account?.photo ? (
            <Image source={account.photo} style={{ width: 72, height: 72 }} accessible={false} />
          ) : account ? (
            <Text style={{ color: '#fff', fontSize: 30, fontWeight: '800' }}>{account.name.charAt(0).toUpperCase()}</Text>
          ) : (
            <Ionicons name="person" size={36} color="#fff" />
          )}
        </View>
        <Text style={{ color: C.ink, fontSize: 20, fontWeight: '800', textAlign: 'center' }}>{account?.name ?? 'Mehmon'}</Text>
        {account ? <Text style={{ color: C.muted, fontSize: 13 }}>{account.email}</Text> : null}
        {!account && !available ? <Text style={{ color: C.muted, fontSize: 13 }}>Google orqali kirish tez kunda</Text> : null}
      </View>
      {!account && available ? <GoogleButton /> : null}

      <ListRow icon="stats-chart-outline" href="/stats" title="Statistika" sub="Soʻzlar, kunlar, natijalar" />
      <ListRow icon="settings-outline" title="Oʻrganish sozlamalari" sub="Daraja, kunlik maqsad" right={soon} />
      <ListRow icon="contrast-outline" title="Dizayn" sub="Yorugʻ / qorongʻi rejim" right={soon} />
      <ListRow icon="globe-outline" title="Ilova tili" sub="Oʻzbekcha" />
      <ListRow icon="help-circle-outline" title="Yordam" right={soon} />
      <ListRow icon="shield-checkmark-outline" href={PRIVACY_URL} title="Maxfiylik siyosati" />
      <ListRow icon="information-circle-outline" title="Ilova haqida" sub="Nemis tili · 0.1.0" />
      {account ? (
        <>
          <Pressable accessibilityRole="button" onPress={signOut}>
            <ListRow icon="log-out-outline" title="Chiqish" sub="Natijalaringiz telefonda qoladi" />
          </Pressable>
          <DeleteAccount />
        </>
      ) : null}
    </TabScreen>
  );
}

/** Two steps on purpose: deleting cannot be undone. */
function DeleteAccount() {
  const { deleteAccount } = useAuth();
  const [step, setStep] = useState<'closed' | 'ask' | 'busy' | 'failed'>('closed');

  if (step === 'closed') {
    return (
      <Pressable accessibilityRole="button" onPress={() => setStep('ask')}>
        <ListRow icon="trash-outline" title="Akkauntni oʻchirish" sub="Ism, email va rasm serverdan oʻchiriladi" />
      </Pressable>
    );
  }
  const busy = step === 'busy';
  const button = { flex: 1, minHeight: 46, borderRadius: 14, alignItems: 'center', justifyContent: 'center', opacity: busy ? 0.6 : 1 } as const;
  return (
    <View style={{ backgroundColor: C.card, borderRadius: 18, borderWidth: 1, borderColor: C.bad, padding: 16, gap: 12 }}>
      <Text style={{ color: C.ink, fontSize: 16, fontWeight: '800' }}>Akkauntingiz oʻchirilsinmi?</Text>
      <Text style={{ color: C.muted, fontSize: 14, lineHeight: 20 }}>
        Ismingiz, emailingiz va rasmingiz serverdan butunlay oʻchiriladi. Buni qaytarib boʻlmaydi. Oʻquv natijalaringiz shu telefonda qoladi.
      </Text>
      {step === 'failed' ? <Text style={{ color: C.bad, fontSize: 13 }}>Oʻchirib boʻlmadi. Internetni tekshirib, qayta urinib koʻring.</Text> : null}
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <Pressable accessibilityRole="button" disabled={busy} onPress={() => setStep('closed')} style={[button, { backgroundColor: C.tealSoft }]}>
          <Text style={{ color: C.teal, fontWeight: '800', fontSize: 15 }}>Bekor qilish</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          disabled={busy}
          onPress={async () => {
            setStep('busy');
            if (!(await deleteAccount())) setStep('failed');
          }}
          style={[button, { backgroundColor: C.bad }]}
        >
          {busy ? <ActivityIndicator color="#fff" /> : <Text style={{ color: '#fff', fontWeight: '800', fontSize: 15 }}>Oʻchirish</Text>}
        </Pressable>
      </View>
    </View>
  );
}

function GoogleButton() {
  const { signIn, busy, error } = useAuth();
  return (
    <View style={{ gap: 8, marginBottom: 6 }}>
      <Pressable
        accessibilityRole="button"
        disabled={busy}
        onPress={signIn}
        style={({ pressed }) => ({
          minHeight: 50,
          borderRadius: 14,
          borderWidth: 1,
          borderColor: '#747775',
          backgroundColor: '#fff',
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 12,
          opacity: pressed || busy ? 0.6 : 1,
        })}
      >
        {busy ? <ActivityIndicator color={C.teal} /> : <GoogleLogo />}
        <Text style={{ color: '#1F1F1F', fontSize: 16, fontWeight: '700' }}>Google orqali kirish</Text>
      </Pressable>
      {error ? (
        <Text style={{ color: C.bad, fontSize: 13, textAlign: 'center' }}>Kirib boʻlmadi. Internetni tekshirib, qayta urinib koʻring.</Text>
      ) : null}
    </View>
  );
}

function GoogleLogo() {
  return (
    <Svg width={20} height={20} viewBox="0 0 48 48">
      <Path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <Path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <Path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <Path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </Svg>
  );
}
