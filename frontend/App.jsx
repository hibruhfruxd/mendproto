import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Text, View, Pressable, StatusBar, Animated, StyleSheet } from 'react-native';
import { NavigationContainer, DefaultTheme, DarkTheme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';

import { AppProvider, useApp } from './src/context/AppContext';
import { ThemeProvider, useTheme } from './src/context/ThemeContext';
import { useResponsive } from './src/theme/responsive';
import AppLogo from './src/components/AppLogo';

import { OnboardingScreen, SignUpScreen, LoginScreen } from './src/screens/AuthScreens';
import { SplashScreen } from './src/screens/SplashScreen';
import { ConsentSettingsScreen } from './src/screens/ConsentSettingsScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { MemoriesScreen, MemoryDetailScreen } from './src/screens/MemoriesScreens';
import { PersonasScreen } from './src/screens/PersonasScreen';
import { ProfileScreen, PrivacyScreen } from './src/screens/ProfileScreens';
import { SettingsScreen } from './src/screens/SettingsScreen';
import { AddMemoryScreen, ProcessingScreen, MemoryReviewScreen } from './src/screens/AddMemoryScreens';
import {
    PersonaIdentityScreen,
    PersonaPersonalityScreen,
    PersonaBoundariesScreen,
    PersonaReadyScreen,
} from './src/screens/PersonaMakerScreens';
import { PersonaChatScreen } from './src/screens/PersonaChatScreen';
import { VoiceConsentScreen } from './src/screens/VoiceConsentScreen';

const Stack = createNativeStackNavigator();
const Tabs = createBottomTabNavigator();

// App start pe logo + name overlay, phir fade out.
function IntroSplash({ onDone }) {
    const { colors } = useTheme();
    const { font } = useResponsive();
    const opacity = useRef(new Animated.Value(1)).current;
    const scale = useRef(new Animated.Value(0.9)).current;

    useEffect(() => {
        Animated.timing(scale, { toValue: 1, duration: 600, useNativeDriver: true }).start();
        const t = setTimeout(() => {
            Animated.timing(opacity, { toValue: 0, duration: 400, useNativeDriver: true }).start(
                () => onDone()
            );
        }, 1300);
        return () => clearTimeout(t);
    }, [onDone, opacity, scale]);

    return (
        <Animated.View
            style={[
                StyleSheet.absoluteFill,
                {
                    backgroundColor: colors.background,
                    alignItems: 'center',
                    justifyContent: 'center',
                    opacity,
                },
            ]}
        >
            <Animated.View style={{ transform: [{ scale }], alignItems: 'center' }}>
                <AppLogo size={150} rounded={0.26} />
                <Text
                    style={{
                        marginTop: 22,
                        fontSize: font(38),
                        fontWeight: '800',
                        color: colors.text,
                        letterSpacing: -1,
                    }}
                >
                    Mendaly
                </Text>
                <Text style={{ marginTop: 6, fontSize: font(14), color: colors.textMuted }}>
                    A safe space for what's still unsaid.
                </Text>
            </Animated.View>
        </Animated.View>
    );
}

// PDF-style tab bar: text labels, active tab tinted pill mein.
function AppTabBar({ state, navigation }) {
    const { colors } = useTheme();
    const insets = useSafeAreaInsets();
    const { s, font } = useResponsive();

    return (
        <View
            style={{
                flexDirection: 'row',
                alignItems: 'center',
                justifyContent: 'space-around',
                backgroundColor: colors.tabBar ?? colors.surface,
                borderTopWidth: 1,
                borderTopColor: colors.border,
                paddingTop: s(10),
                paddingBottom: Math.max(insets.bottom, s(10)),
                paddingHorizontal: s(8),
            }}
        >
            {state.routes.map((route, index) => {
                const focused = state.index === index;

                const onPress = () => {
                    const event = navigation.emit({
                        type: 'tabPress',
                        target: route.key,
                        canPreventDefault: true,
                    });
                    if (!focused && !event.defaultPrevented) {
                        navigation.navigate(route.name);
                    }
                };

                return (
                    <Pressable
                        key={route.key}
                        onPress={onPress}
                        accessibilityRole="button"
                        accessibilityState={{ selected: focused }}
                        style={{
                            paddingVertical: s(7),
                            paddingHorizontal: s(16),
                            borderRadius: 999,
                            backgroundColor: focused ? colors.primary + '26' : 'transparent',
                        }}
                    >
                        <Text
                            style={{
                                fontSize: font(12),
                                fontWeight: focused ? '700' : '500',
                                color: focused ? colors.primary : colors.tabInactive ?? colors.textMuted,
                            }}
                        >
                            {route.name}
                        </Text>
                    </Pressable>
                );
            })}
        </View>
    );
}

function MainTabs() {
    return (
        <Tabs.Navigator
            tabBar={(props) => <AppTabBar {...props} />}
            screenOptions={{ headerShown: false }}
        >
            <Tabs.Screen name="Home" component={HomeScreen} />
            <Tabs.Screen name="Memories" component={MemoriesScreen} />
            <Tabs.Screen name="Personas" component={PersonasScreen} />
            <Tabs.Screen name="Profile" component={ProfileScreen} />
        </Tabs.Navigator>
    );
}

function Root() {
    const { user, consentDone, booting } = useApp();
    const { colors } = useTheme();

    if (booting) {
        return (
            <View style={{ flex: 1, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
                <Text style={{ color: colors.textMuted, fontSize: 16 }}>Mendaly…</Text>
            </View>
        );
    }

    const screenOptions = useMemo(
        () => ({
            headerShown: false,
            animation: 'fade',
            contentStyle: { backgroundColor: colors.background },
        }),
        [colors]
    );

    if (!user) {
        return (
            <Stack.Navigator screenOptions={screenOptions}>
                <Stack.Screen name="Splash" component={SplashScreen} />
                <Stack.Screen name="Onboarding" component={OnboardingScreen} />
                <Stack.Screen name="SignUp" component={SignUpScreen} />
                <Stack.Screen name="Login" component={LoginScreen} />
            </Stack.Navigator>
        );
    }

    return (
        <Stack.Navigator
            screenOptions={screenOptions}
            initialRouteName={consentDone ? 'Main' : 'ConsentSettings'}
        >
            <Stack.Screen name="ConsentSettings" component={ConsentSettingsScreen} />
            <Stack.Screen name="Main" component={MainTabs} />
            <Stack.Screen name="AddMemory" component={AddMemoryScreen} />
            <Stack.Screen name="Processing" component={ProcessingScreen} />
            <Stack.Screen name="MemoryReview" component={MemoryReviewScreen} />
            <Stack.Screen name="MemoryDetail" component={MemoryDetailScreen} />
            <Stack.Screen name="PersonaIdentity" component={PersonaIdentityScreen} />
            <Stack.Screen name="PersonaPersonality" component={PersonaPersonalityScreen} />
            <Stack.Screen name="PersonaBoundaries" component={PersonaBoundariesScreen} />
            <Stack.Screen name="PersonaReady" component={PersonaReadyScreen} />
            <Stack.Screen name="PersonaChat" component={PersonaChatScreen} />
            <Stack.Screen name="VoiceConsent" component={VoiceConsentScreen} />
            <Stack.Screen name="Privacy" component={PrivacyScreen} />
            <Stack.Screen name="Settings" component={SettingsScreen} />
        </Stack.Navigator>
    );
}

// ThemeProvider ke andar, taaki active theme read kar sake.
function ThemedApp() {
    const { mode, colors } = useTheme();
    const [showIntro, setShowIntro] = useState(true);

    const navTheme = useMemo(() => {
        const base = mode === 'dark' ? DarkTheme : DefaultTheme;
        return {
            ...base,
            colors: {
                ...base.colors,
                background: colors.background,
                card: colors.surface,
                text: colors.text,
                border: colors.border,
                primary: colors.primary,
                notification: colors.danger,
            },
        };
    }, [mode, colors]);

    return (
        <View style={{ flex: 1, backgroundColor: colors.background }}>
            <StatusBar
                barStyle={mode === 'light' ? 'dark-content' : 'light-content'}
                backgroundColor="transparent"
                translucent
            />
            <NavigationContainer theme={navTheme}>
                <Root />
            </NavigationContainer>
            {showIntro && <IntroSplash onDone={() => setShowIntro(false)} />}
        </View>
    );
}

export default function App() {
    return (
        <SafeAreaProvider>
            <ThemeProvider>
                <AppProvider>
                    <ThemedApp />
                </AppProvider>
            </ThemeProvider>
        </SafeAreaProvider>
    );
}