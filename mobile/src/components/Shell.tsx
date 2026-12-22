import Ionicons from '@expo/vector-icons/Ionicons';
import { LinearGradient } from 'expo-linear-gradient';
import { Link, router, type Href } from 'expo-router';
import type { ReactNode } from 'react';
import { Pressable, ScrollView, Text, View, type StyleProp, type ViewStyle } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { TabBar, type Tab } from '@/components/TabBar';
import { Bar, C, GRAD, LevelBadge, type IconName } from '@/components/ui';

/** A main screen: big title row, scrolling content, bottom tab bar. */
export function TabScreen({ tab, title, back, right, children }: {
  tab: Tab; title?: string; back?: boolean; right?: ReactNode; children: ReactNode;
}) {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ flex: 1, backgroundColor: C.page }}>
      <View style={{ paddingTop: insets.top + 8, paddingHorizontal: 18, paddingBottom: 6, flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        {back ? (
          <Pressable accessibilityLabel="Orqaga" onPress={() => (router.canGoBack() ? router.back() : router.replace('/'))} hitSlop={10}>
            <Ionicons name="arrow-back" size={24} color={C.ink} />
          </Pressable>
        ) : null}
        <Text style={{ flex: 1, color: C.ink, fontSize: 24, fontWeight: '800' }}>{title}</Text>
        {right}
      </View>
      <ScrollView contentContainerStyle={{ padding: 18, paddingTop: 8, paddingBottom: 32, gap: 12, maxWidth: 720, width: '100%', alignSelf: 'center' }}>
        {children}
      </ScrollView>
      <TabBar active={tab} />
    </View>
  );
}

/** The violet gradient card used for the big summaries. */
export function GradCard({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return (
    <LinearGradient colors={GRAD} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[{ borderRadius: 22, padding: 20 }, style]}>
      {children}
    </LinearGradient>
  );
}

/** A white list row: badge or icon on the left, title + subtitle, optional bar, chevron. */
export function ListRow({ href, level, icon, badge, title, sub, value, right, disabled }: {
  href?: Href; level?: string; icon?: IconName; badge?: string; title: string; sub?: string;
  value?: number; right?: ReactNode; disabled?: boolean;
}) {
  const body = (
    <View
      style={{
        backgroundColor: C.card,
        borderRadius: 18,
        borderWidth: 1,
        borderColor: C.line,
        padding: 14,
        flexDirection: 'row',
        alignItems: 'center',
        gap: 14,
        opacity: disabled ? 0.6 : 1,
      }}
    >
      {level ? <LevelBadge level={level} muted={disabled} /> : null}
      {badge ? (
        <View style={{ minWidth: 46, height: 40, borderRadius: 12, backgroundColor: C.tealSoft, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 6 }}>
          <Text style={{ color: C.teal, fontWeight: '800', fontSize: 13 }}>{badge}</Text>
        </View>
      ) : null}
      {icon ? <Ionicons name={icon} size={22} color={C.teal} /> : null}
      <View style={{ flex: 1, gap: 3 }}>
        <Text style={{ color: C.ink, fontSize: 16, fontWeight: '800' }}>{title}</Text>
        {sub ? <Text style={{ color: C.muted, fontSize: 13 }}>{sub}</Text> : null}
        {value !== undefined ? <View style={{ marginTop: 5, maxWidth: 160 }}><Bar value={value} color={level ? '#6366F1' : C.teal} /></View> : null}
      </View>
      {right ?? (href ? <Ionicons name="chevron-forward" size={20} color={C.muted} /> : null)}
    </View>
  );
  if (!href || disabled) return body;
  return (
    <Link href={href} asChild>
      <Pressable accessibilityRole="button">{body}</Pressable>
    </Link>
  );
}
