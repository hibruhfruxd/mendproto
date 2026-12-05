import React, { useMemo, useState } from 'react';
import { View, Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { Screen, Header, Title, Body, Caption, Button, Field } from '../components/ui';

export function SplashScreen({ navigation }) {
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);

    return (
        <Screen style={{ justifyContent: 'space-between', paddingVertical: 80 }}>
            <View style={{ alignItems: 'center' }}>
                <Title style={{ fontSize: 44, marginBottom: 4 }}>mendly</Title>
                <Body style={styles.muted}>A safe space for what's still unsaid.</Body>
            </View>
            <View>
                <Button title="Get started" onPress={() => navigation.navigate('Onboarding')} />
                <Button
                    title="I already have an account"
                    variant="ghost"
                    style={{ marginTop: 12 }}
                    onPress={() => navigation.navigate('Login')}
                />
            </View>
        </Screen>
    );
}

const PAGES = [
    {
        title: 'Nothing is saved without your yes.',
        body: 'mendly turns the memories you choose into gentle AI personas. You decide what goes in, who sees it and when it is deleted.',
    },
    {
        title: 'Consent first',
        body: 'Every memory needs your approval.',
    },
    {
        title: 'Private by default',
        body: 'Personas stay in your account unless you share them.',
    },
];

export function OnboardingScreen({ navigation }) {
    const [i, setI] = useState(0);
    const page = PAGES[i];
    const last = i === PAGES.length - 1;

    return (
        <Screen>
            <Header
                title={`${i + 1} / ${PAGES.length}`}
                onBack={() => (i === 0 ? navigation.goBack() : setI(i - 1))}
            />
            <View style={{ flex: 1, justifyContent: 'center' }}>
                <Title>{page.title}</Title>
                <Body>{page.body}</Body>
            </View>
            <Button
                title="Continue"
                onPress={() => (last ? navigation.navigate('SignUp') : setI(i + 1))}
            />
        </Screen>
    );
}

export function SignUpScreen({ navigation }) {
    const { signUp } = useApp();
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);

    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [busy, setBusy] = useState(false);

    const submit = async () => {
        if (!name.trim() || !email.trim() || !password) {
            return Alert.alert('Missing details', 'Fill in name, email and password.');
        }
        try {
            setBusy(true);
            await signUp(name.trim(), email.trim(), password); // switches navigator automatically
        } catch (e) {
            setBusy(false);
            Alert.alert('Could not create account', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Sign up" onBack={navigation.goBack} />
            <Title>Create your account</Title>
            <Body style={styles.bodySpaced}>Start with your details. You will choose what to share later.</Body>
            <Field label="Name" value={name} onChangeText={setName} placeholder="Ana Sharma" />
            <Field
                label="Email"
                value={email}
                onChangeText={setEmail}
                placeholder="ana@email.com"
                keyboardType="email-address"
                autoCapitalize="none"
            />
            <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry />
            <Button title="Create account" onPress={submit} disabled={busy} />
            <Caption style={styles.or}>or</Caption>
            <Button
                title="Continue with Google"
                variant="secondary"
                onPress={() => Alert.alert('Not connected', 'Google sign-in needs OAuth set up on your backend.')}
            />
        </Screen>
    );
}

export function LoginScreen({ navigation }) {
    const { logIn } = useApp();
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);

    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [busy, setBusy] = useState(false);

    const submit = async () => {
        if (!email.trim() || !password) {
            return Alert.alert('Missing details', 'Enter your email and password.');
        }
        try {
            setBusy(true);
            await logIn(email.trim(), password);
        } catch (e) {
            setBusy(false);
            Alert.alert('Could not log in', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Log in" onBack={navigation.goBack} />
            <Title>Welcome back</Title>
            <Body style={styles.bodySpaced}>Your memories are right where you left them.</Body>
            <Field
                label="Email"
                value={email}
                onChangeText={setEmail}
                keyboardType="email-address"
                autoCapitalize="none"
            />
            <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry />
            <Button
                title="Forgot password?"
                variant="ghost"
                style={styles.forgot}
                onPress={() => Alert.alert('Not connected', 'Password reset needs your backend.')}
            />
            <Button title="Log in" onPress={submit} disabled={busy} style={{ marginTop: 16 }} />
            <Button
                title="Use Face ID"
                variant="secondary"
                style={{ marginTop: 12 }}
                onPress={() => Alert.alert('Not connected', 'Biometric login needs native setup.')}
            />
            <Button
                title="New here? Create account"
                variant="ghost"
                style={{ marginTop: 12 }}
                onPress={() => navigation.navigate('SignUp')}
            />
        </Screen>
    );
}

const makeStyles = (c) => ({
    muted: { color: c.textMuted },
    bodySpaced: { marginBottom: 24, color: c.textMuted },
    or: { textAlign: 'center', marginVertical: 16, color: c.textMuted },
    forgot: { alignSelf: 'flex-start', height: 36, paddingHorizontal: 0 },
});