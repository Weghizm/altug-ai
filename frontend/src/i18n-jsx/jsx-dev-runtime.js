import * as runtime from 'react/jsx-dev-runtime';
import { translateProps } from './translateProps';

export const Fragment = runtime.Fragment;
export const jsxDEV = (type, props, ...rest) => runtime.jsxDEV(type, translateProps(type, props), ...rest);
