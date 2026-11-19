import { useWindowDimensions, PixelRatio } from 'react-native';

// Design base: PDF ka phone frame (iPhone 14 style)
const BASE_W = 390;
const BASE_H = 844;

export function useResponsive() {
    const { width, height } = useWindowDimensions();

    const wScale = width / BASE_W;
    const hScale = height / BASE_H;

    // Width ke hisaab se scale (padding, icons, avatar)
    const s = (size) => Math.round(size * Math.min(wScale, 1.3));
    // Height ke hisaab se (vertical gaps)
    const vs = (size) => Math.round(size * Math.min(hScale, 1.3));
    // Fonts: half-scaling, taaki bade phone pe bhi bhaari na lage
    const ms = (size, factor = 0.5) =>
        Math.round(size + (s(size) - size) * factor);
    // User ki system font size setting ko cap karo
    const font = (size) =>
        Math.round(PixelRatio.roundToNearestPixel(ms(size)));

    const isTablet = width >= 600;
    const contentWidth = isTablet ? 520 : width; // tablet pe center column

    return { width, height, s, vs, ms, font, isTablet, contentWidth };
}