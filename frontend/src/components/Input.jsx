import React from 'react';
import { TextInput, StyleSheet } from 'react-native';
import { colors, radius } from '../theme';

export default function Input({ style, ...props }) {
  return (
    <TextInput
      placeholderTextColor={colors.faint}
      style={[styles.input, style]}
      {...props}
    />
  );
}

const styles = StyleSheet.create({
  input: {
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    borderRadius: 26,
    paddingHorizontal: 18,
    paddingVertical: 13,
    color: '#fff',
    fontSize: 15,
  },
});

