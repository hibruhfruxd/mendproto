import React from 'react';
import { View, Text } from 'react-native';
import { P } from '../theme/palette';

export default function Avatar({ letter = 'A', size = 48 }) {
    return (
        <View
            style={{
                width: size,
                height: size,
                borderRadius: size / 2,
                backgroundColor: P.surface2,
                borderWidth: 1,
                borderColor: P.orangeBorder,
                alignItems: 'center',
                justifyContent: 'center',
            }}
        >
            <Text style={{ color: P.orange, fontSize: size * 0.4, fontWeight: '600' }}>{letter}</Text>
        </View>
    );
}