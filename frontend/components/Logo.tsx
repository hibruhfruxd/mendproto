import React from 'react';
import Svg, { Circle, Path } from 'react-native-svg';

export function Logo({ width = 46, dot = '#FFFFFF', curve = '#FF7A1A' }: { width?: number; dot?: string; curve?: string }) {
  const h = (width * 270) / 752;
  return (
    <Svg width={width} height={h} viewBox="0 0 752 270">
      <Circle cx={216} cy={89} r={27} fill={dot} />
      <Circle cx={376} cy={27} r={27} fill={dot} />
      <Circle cx={536} cy={89} r={27} fill={dot} />
      <Path d="M14 244C140 240 260 107 376 107S612 240 738 244" stroke={curve} strokeWidth={16} strokeLinecap="round" fill="none" />
    </Svg>
  );
}
