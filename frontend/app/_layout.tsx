import { Stack } from 'expo-router';
import { useFonts, DMSans_400Regular, DMSans_500Medium, DMSans_700Bold } from '@expo-google-fonts/dm-sans';
import { View } from 'react-native';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { AppProvider } from '@/contexts/AppContext';
import { PersonaDraftProvider } from '@/contexts/PersonaDraftContext';

export default function RootLayout() {
  const [loaded] = useFonts({ DMSans_400Regular, DMSans_500Medium, DMSans_700Bold });
  if (!loaded) return <View style={{ flex: 1, backgroundColor: '#060606' }} />;
  return (
    <ThemeProvider>
      <AppProvider>
        <PersonaDraftProvider>
          <Stack screenOptions={{ headerShown: false, animation: 'fade', contentStyle: { backgroundColor: 'transparent' } }} />
        </PersonaDraftProvider>
      </AppProvider>
    </ThemeProvider>
  );
}
