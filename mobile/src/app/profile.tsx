import Ionicons from '@expo/vector-icons/Ionicons';
import { Text, View } from 'react-native';

import { ListRow, TabScreen } from '@/components/Shell';
import { C } from '@/components/ui';

const soon = <Text style={{ color: C.muted, fontSize: 12 }}>Tez kunda</Text>;

/** Profile and settings. Sign-in, design and preferences arrive with the next sprints. */
export default function Profile() {
  return (
    <TabScreen tab="profile" title="Profil sozlamalari">
      <View style={{ alignItems: 'center', gap: 6, marginVertical: 6 }}>
        <View style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: C.teal, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="person" size={36} color="#fff" />
        </View>
        <Text style={{ color: C.ink, fontSize: 20, fontWeight: '800' }}>Mehmon</Text>
        <Text style={{ color: C.muted, fontSize: 13 }}>Google orqali kirish tez kunda</Text>
      </View>

      <ListRow icon="stats-chart-outline" href="/stats" title="Statistika" sub="Soʻzlar, kunlar, natijalar" />
      <ListRow icon="settings-outline" title="Oʻrganish sozlamalari" sub="Daraja, kunlik maqsad" right={soon} />
      <ListRow icon="contrast-outline" title="Dizayn" sub="Yorugʻ / qorongʻi rejim" right={soon} />
      <ListRow icon="globe-outline" title="Ilova tili" sub="Oʻzbekcha" />
      <ListRow icon="help-circle-outline" title="Yordam" right={soon} />
      <ListRow icon="information-circle-outline" title="Ilova haqida" sub="Nemis tili · 0.1.0" />
    </TabScreen>
  );
}
