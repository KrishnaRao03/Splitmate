import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { api } from '@/api/client';
import { AppText as Text } from '@/components/AppText';
import { Icon } from '@/components/Icon';
import { Screen } from '@/components/Screen';
import { EmptyState, ErrorState, LoadingState } from '@/components/States';
import { colors, fonts, spacing } from '@/theme/colors';
import { typography } from '@/theme/typography';
import { formatDate } from '@/utils/dates';
import { formatMoney } from '@/utils/money';
import type { GroupExpenses, RootStackParamList } from '@/types';

type Props = NativeStackScreenProps<RootStackParamList, 'AllExpenses'>;

/** Every expense you share in, one section per group (A to Z), opened from Home's Recent expenses "View all". */
export function AllExpensesScreen({ navigation }: Props) {
  const [sections, setSections] = useState<GroupExpenses[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setSections(await api.allExpenses());
      setError(null);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Try again.');
    }
  }, []);

  useFocusEffect(useCallback(() => {
    load();
  }, [load]));

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }, [load]);

  if (!sections) {
    return error ? <ErrorState message={error} onRetry={load} /> : <LoadingState label="Loading your expenses..." />;
  }

  if (!sections.length) {
    return (
      <Screen onRefresh={refresh} refreshing={refreshing}>
        <EmptyState label="No expenses yet. Split a bill to see it here." icon="receipt-outline" />
      </Screen>
    );
  }

  return (
    <Screen onRefresh={refresh} refreshing={refreshing}>
      {sections.map(section => {
        const money = (value: number) => formatMoney(value, section.currency);
        const open = () => navigation.navigate('GroupDetail', { groupId: section.group_id, groupName: section.group_name });
        return (
          <View key={section.group_id} style={styles.section}>
            <Pressable accessibilityRole="button" onPress={open} style={styles.head}>
              <View style={styles.flex}>
                <Text style={styles.title} numberOfLines={1}>{section.group_name}</Text>
                <Text style={styles.meta}>
                  {section.expenses.length} {section.expenses.length === 1 ? 'expense' : 'expenses'} · {money(section.total)}
                </Text>
              </View>
              <Icon name="chevron-forward" size={16} color={colors.muted} />
            </Pressable>
            {section.expenses.map(expense => (
              <Pressable key={expense.id} accessibilityRole="button" onPress={open} style={styles.line}>
                <View style={styles.flex}>
                  <Text style={styles.lineTitle} numberOfLines={1}>{expense.description}</Text>
                  <Text style={styles.meta} numberOfLines={1}>
                    {expense.paid_by} paid{expense.date ? ` · ${formatDate(expense.date)}` : ''} · {expense.category}
                  </Text>
                </View>
                <Text style={styles.amount}>{money(expense.amount)}</Text>
              </Pressable>
            ))}
          </View>
        );
      })}
    </Screen>
  );
}

const styles = StyleSheet.create({
  section: {
    gap: spacing.xs
  },
  head: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingBottom: spacing.sm
  },
  title: {
    ...typography.h2,
    color: colors.ink
  },
  line: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.md,
    borderTopWidth: 1.5,
    borderTopColor: colors.borderStrong
  },
  lineTitle: {
    ...typography.h3,
    fontFamily: fonts.semiBold,
    color: colors.ink
  },
  amount: {
    fontFamily: fonts.mono,
    fontSize: 15,
    lineHeight: 20,
    color: colors.ink
  },
  meta: {
    ...typography.caption,
    color: colors.muted
  },
  flex: {
    flex: 1
  }
});
