import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Icon } from '@/components/Icon';

import { api, type ApiError } from '@/api/client';
import { AppButton } from '@/components/AppButton';
import { AppText as Text } from '@/components/AppText';
import { Card } from '@/components/Card';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { useAuth } from '@/state/AuthContext';
import { colors, radius, spacing } from '@/theme/colors';
import { typography } from '@/theme/typography';
import type { RootStackParamList } from '@/types';
import { formatMoney, parseAmount } from '@/utils/money';
import { emailError, phoneError, suggestedEmail } from '@/utils/validation';
import { POINTS } from '@/utils/points';
import { sendTextInvite } from '@/utils/textInvite';

/** The contacts typed in the box, each listed once so a repeat isn't counted as another person. */
function splitContacts(value: string) {
  return [...new Set(value.split(/[,;\n]+/).map(part => part.trim()).filter(Boolean))];
}

/** Why this contact can't be used, or '' when it looks like a real email or phone number. */
function contactError(value: string) {
  return value.includes('@') ? emailError(value) : phoneError(value);
}

type Props = NativeStackScreenProps<RootStackParamList, 'QuickSplit'>;

/** Split one bill equally with friends by email or phone, without making a group first. */
export function QuickSplitScreen({ navigation, route }: Props) {
  const auth = useAuth();
  const [contact, setContact] = useState('');
  const [contacts, setContacts] = useState<string[]>(route.params?.contacts ?? []);
  const [description, setDescription] = useState('');
  const [amountText, setAmountText] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [saving, setSaving] = useState(false);
  const [suggestion, setSuggestion] = useState('');
  // Numbers with no Splitmate account yet, each with a button that opens Messages with an invite typed out.
  const [phonesToText, setPhonesToText] = useState<string[]>([]);
  const [texting, setTexting] = useState('');

  const amount = parseAmount(amountText);
  const people = contacts.length + 1;
  const share = amount ? Math.floor((amount / people) * 100) / 100 : null;

  function addContact() {
    const parts = splitContacts(contact);
    if (!parts.length) {
      return;
    }
    const bad = parts.find(part => contactError(part));
    if (bad) {
      setError(contactError(bad));
      setSuggestion(suggestedEmail(bad));
      return;
    }
    setContacts(current => [...current, ...parts.filter(part => !current.includes(part))]);
    setContact('');
    setError('');
    setSuggestion('');
  }

  /** People who aren't on Splitmate yet get an invite: an email straight away, or a text the user sends. */
  async function inviteMissing(missing: string[]) {
    const emails = missing.filter(item => item.includes('@'));
    const phones = missing.filter(item => !item.includes('@'));
    const invited: string[] = [];
    for (const email of emails) {
      try {
        await api.inviteSplitmate(email);
        invited.push(email);
      } catch {
        // Reported below as not invited.
      }
    }
    const parts: string[] = [];
    if (invited.length) {
      parts.push(`${invited.join(', ')} ${invited.length === 1 ? 'is' : 'are'} not on Splitmate yet, so we emailed ${invited.length === 1 ? 'them' : 'each of them'} an invite. Split again once they've joined, or remove them to split with the others now. You earn ${POINTS.friendJoins} points for each friend who joins.`);
    }
    const failed = emails.filter(email => !invited.includes(email));
    if (failed.length) {
      parts.push(`We couldn't send an invite to ${failed.join(', ')}. Try again in a little while.`);
    }
    if (phones.length) {
      parts.push(`${phones.join(', ')} ${phones.length === 1 ? 'is' : 'are'} not on Splitmate yet. Text ${phones.length === 1 ? 'them' : 'each of them'} an invite below, then split again once they've joined (with this number on their profile), or remove them to split with the others now.`);
    }
    setPhonesToText(phones);
    setNotice(parts.join(' '));
  }

  async function textInvite(phone: string) {
    setTexting(phone);
    try {
      const result = await api.textSplitmateInvite(phone);
      await sendTextInvite(result.phone, result.sms_message);
    } catch (textError) {
      setError(textError instanceof Error ? textError.message : 'Could not write the invite. Try again.');
    } finally {
      setTexting('');
    }
  }

  async function split() {
    const all = [...contacts, ...splitContacts(contact).filter(part => !contacts.includes(part))];
    setNotice('');
    setSuggestion('');
    setPhonesToText([]);
    const bad = all.find(part => contactError(part));
    if (bad) {
      setError(contactError(bad));
      setSuggestion(suggestedEmail(bad));
      return;
    }
    if (!all.length) {
      setError('Add at least one friend by email or phone number.');
      return;
    }
    if (!description.trim()) {
      setError('Say what it was for, like "Dinner".');
      return;
    }
    if (!amount || amount <= 0) {
      setError('Enter the total amount.');
      return;
    }
    setError('');
    setSaving(true);
    try {
      const result = await api.quickSplit(all, description.trim(), amount);
      navigation.replace('SplitRequested', { groupId: result.group.id, groupName: result.group.name, expense: result.expense });
    } catch (splitError) {
      const apiError = splitError as ApiError;
      const missing = apiError.data?.not_found;
      if (Array.isArray(missing) && missing.length) {
        setError('');
        await inviteMissing(missing.map(String));
      } else {
        setError(apiError.message || 'Could not split this. Try again.');
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <Screen>
      <Card>
        <Text style={styles.title}>Quick split</Text>
        <Text style={styles.muted}>Split one bill equally with friends. No group needed; the same friends share one running balance.</Text>

        <TextField
          label="Friends (email or phone)"
          value={contact}
          onChangeText={setContact}
          onSubmitEditing={addContact}
          autoCapitalize="none"
          keyboardType="email-address"
          placeholder="sam@email.com or 416 555 0123"
        />
        <AppButton icon="person-add-outline" variant="outline" onPress={addContact}>Add friend</AppButton>
        {contacts.length ? (
          <View style={styles.chips}>
            {contacts.map(item => (
              <Pressable
                key={item}
                accessibilityRole="button"
                accessibilityLabel={`Remove ${item}`}
                onPress={() => setContacts(current => current.filter(value => value !== item))}
                style={styles.chip}
              >
                <Text style={styles.chipText}>{item}</Text>
                <Icon name="close" size={14} color={colors.primaryDark} />
              </Pressable>
            ))}
          </View>
        ) : null}

        <TextField label="What was it for?" value={description} onChangeText={setDescription} placeholder="Dinner, Uber, Movie tickets" />
        <TextField label="Total amount" value={amountText} onChangeText={setAmountText} keyboardType="decimal-pad" placeholder="60.00" />

        {share ? (
          <Text style={styles.summary}>
            {people} people · about {formatMoney(share, auth.currencyCode)} each. You paid, so they'll owe you.
          </Text>
        ) : null}
        {error ? <Text style={styles.error}>{error}</Text> : null}
        {suggestion ? (
          <AppButton
            icon="checkmark-outline"
            variant="outline"
            onPress={() => {
              setContacts(current => {
                const fixed = current.map(item => (suggestedEmail(item) === suggestion ? suggestion : item));
                return fixed.includes(suggestion) ? fixed : [...fixed, suggestion];
              });
              setContact(splitContacts(contact).filter(part => suggestedEmail(part) !== suggestion).join(', '));
              setError('');
              setSuggestion('');
            }}
          >
            {`Use ${suggestion}`}
          </AppButton>
        ) : null}
        {notice ? <Text style={styles.notice}>{notice}</Text> : null}
        {phonesToText.map(phone => (
          <AppButton key={phone} icon="phone-portrait-outline" variant="outline" loading={texting === phone} onPress={() => textInvite(phone)}>
            {`Text ${phone} an invite`}
          </AppButton>
        ))}

        <AppButton icon="flash-outline" loading={saving} onPress={split}>Split it</AppButton>
      </Card>
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: {
    ...typography.h3,
    color: colors.ink
  },
  muted: {
    ...typography.body,
    color: colors.muted
  },
  chips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xs
  },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: spacing.sm,
    paddingVertical: 4,
    borderRadius: radius.pill,
    backgroundColor: colors.primarySoft,
    borderWidth: 1,
    borderColor: colors.border
  },
  chipText: {
    ...typography.label,
    color: colors.primaryDark
  },
  summary: {
    ...typography.body,
    color: colors.ink
  },
  error: {
    ...typography.body,
    color: colors.danger
  },
  notice: {
    ...typography.body,
    color: colors.success
  }
});
