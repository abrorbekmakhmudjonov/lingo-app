import Ionicons from '@expo/vector-icons/Ionicons';
import { router, type Href } from 'expo-router';
import { Pressable, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { C, type IconName } from '@/components/ui';

export type Tab = 'home' | 'vocabulary' | 'learn' | 'profile';

const TABS: { id: Tab; href: Href; label: string; icon: IconName; iconOn: IconName }[] = [
  { id: 'home', href: '/', label: 'Bosh sahifa', icon: 'home-outline', iconOn: 'home' },
  { id: 'vocabulary', href: '/vocabulary', label: 'Lugʻat', icon: 'book-outline', iconOn: 'book' },
  { id: 'learn', href: '/learn', label: 'Oʻrganish', icon: 'school-outline', iconOn: 'school' },
  { id: 'profile', href: '/profile', label: 'Profil', icon: 'person-outline', iconOn: 'person' },
];

/** The bottom navigation bar of the four main screens. */
export function TabBar({ active }: { active: Tab }) {
  const insets = useSafeAreaInsets();
  return (
    <View
      style={{
        flexDirection: 'row',
        backgroundColor: C.card,
        borderTopWidth: 1,
        borderTopColor: C.line,
        paddingTop: 8,
        paddingBottom: Math.max(insets.bottom, 8),
      }}
    >
      {TABS.map((t) => {
        const on = t.id === active;
        return (
          <Pressable
            key={t.id}
            accessibilityRole="tab"
            accessibilityState={{ selected: on }}
            onPress={() => !on && router.replace(t.href)}
            style={{ flex: 1, alignItems: 'center', gap: 3 }}
          >
            <Ionicons name={on ? t.iconOn : t.icon} size={23} color={on ? C.teal : C.muted} />
            <Text style={{ fontSize: 11, fontWeight: on ? '800' : '600', color: on ? C.teal : C.muted }}>{t.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}
