import { Dimensions } from 'react-native';
import { BASE_W } from '@/constants/layout';

export const s = (n: number) => (Dimensions.get('window').width / BASE_W) * n;
export const sw = (n: number) => s(n);
export const sh = (n: number) => (Dimensions.get('window').height / 844) * n;
