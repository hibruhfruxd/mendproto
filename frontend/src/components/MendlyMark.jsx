import React from 'react';
import { View } from 'react-native';
import { P } from '../theme/palette';

export default function MendlyMark({ width = 90 }) {
    const dot = width * 0.07;
    return (
        <View style={{ width, height: width * 0.5, alignItems: 'center', justifyContent: 'flex-end' }}>
            <View style={{ flexDirection: 'row', gap: width * 0.12, marginBottom: width * 0.08 }}>
                <View style={{ width: dot, height: dot, borderRadius: dot / 2, backgroundColor: P.orange }} />
                <View style={{ width: dot * 1.3, height: dot * 1.3, borderRadius: dot, backgroundColor: P.orange }} />
                <View style={{ width: dot, height: dot, borderRadius: dot / 2, backgroundColor: P.orange }} />
            </View>
            <View
                style={{
                    width: width * 0.9,
                    height: width * 0.22,
                    borderBottomWidth: 3,
                    borderColor: P.orange,
                    borderBottomLeftRadius: width,
                    borderBottomRightRadius: width,
                }}
            />
        </View>
    );
}