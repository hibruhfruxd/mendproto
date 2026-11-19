import React from 'react';
import { Image, View } from 'react-native';
import { useTheme } from '../context/ThemeContext';

const LOGO_DARK = require('../../assets/logo.jpeg');
const LOGO_LIGHT = require('../../assets/image.png');

export default function AppLogo({ size = 96, rounded = 0.24, style }) {
  const { mode } = useTheme();
  const isDark = mode === 'dark';

  return (
    <View
      style={[
        {
          width: size,
          height: size,
          borderRadius: size * rounded,
          overflow: 'hidden',
          backgroundColor: isDark ? '#000000' : '#FFFFFF',
        },
        style,
      ]}
    >
      <Image
        source={isDark ? LOGO_DARK : LOGO_LIGHT}
        style={{ width: size, height: size }}
        resizeMode="cover"
      />
    </View>
  );
}