import React from 'react';
import Svg, { Path, Circle, Line } from 'react-native-svg';

const icons = {
  home: (color, sw) => (
    <Path
      d="M3 10.5L12 3l9 7.5V21H15v-5h-6v5H3V10.5z"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  chat: (color, sw) => (
    <Path
      d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2v10z"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  journal: (color, sw) => (
    <Path
      d="M4 4h16v16H4V4zm4 4h8M8 12h8M8 16h4"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  user: (color, sw) => (
    <>
      <Circle cx="12" cy="8" r="4" stroke={color} strokeWidth={sw} fill="none" />
      <Path
        d="M4 20c0-4 3.6-7 8-7s8 3 8 7"
        stroke={color}
        strokeWidth={sw}
        strokeLinecap="round"
        fill="none"
      />
    </>
  ),
  mic: (color, sw) => (
    <>
      <Path
        d="M12 2a3 3 0 013 3v7a3 3 0 01-6 0V5a3 3 0 013-3z"
        stroke={color}
        strokeWidth={sw}
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
      <Path
        d="M19 10v2a7 7 0 01-14 0v-2M12 19v3M9 22h6"
        stroke={color}
        strokeWidth={sw}
        strokeLinecap="round"
        fill="none"
      />
    </>
  ),
  plus: (color, sw) => (
    <Path
      d="M12 5v14M5 12h14"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      fill="none"
    />
  ),
  back: (color, sw) => (
    <Path
      d="M19 12H5M12 5l-7 7 7 7"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  lock: (color, sw) => (
    <>
      <Path
        d="M18 11H6V21h12V11z"
        stroke={color}
        strokeWidth={sw}
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
      <Path
        d="M8 11V7a4 4 0 018 0v4"
        stroke={color}
        strokeWidth={sw}
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </>
  ),
  check: (color, sw) => (
    <Path
      d="M20 6L9 17l-5-5"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  send: (color, sw) => (
    <Path
      d="M22 2L11 13M22 2L15 22l-4-9-9-4 20-7z"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
  x: (color, sw) => (
    <Path
      d="M18 6L6 18M6 6l12 12"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      fill="none"
    />
  ),
  more: (color, sw) => (
    <>
      <Circle cx="5" cy="12" r="1.2" fill={color} />
      <Circle cx="12" cy="12" r="1.2" fill={color} />
      <Circle cx="19" cy="12" r="1.2" fill={color} />
    </>
  ),
  wave: (color, sw) => (
    <Path
      d="M2 12c1-4 2-6 4-6s3 8 5 8 3-10 5-10 3 6 4 8"
      stroke={color}
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
  ),
};

export default function Icon({
  name,
  size = 24,
  color = '#fff',
  strokeWidth = 1.8,
}) {
  const renderIcon = icons[name];
  if (!renderIcon) return null;
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24">
      {renderIcon(color, strokeWidth)}
    </Svg>
  );
}

