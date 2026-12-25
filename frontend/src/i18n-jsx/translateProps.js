import { isTranslating, tx } from '../i18nRuntime';

const ATTRIBUTES = ['placeholder', 'title', 'aria-label', 'alt'];

/** Yalnızca HTML öğelerinin metinlerini çevirir. translate="no" olan öğe atlanır. */
export function translateProps(type, props) {
  if (!isTranslating() || !props || typeof type === 'function' || props.translate === 'no') return props;
  let next = props;
  const set = (key, value) => {
    if (value === next[key]) return;
    if (next === props) next = { ...props };
    next[key] = value;
  };
  const { children } = props;
  if (typeof children === 'string') set('children', tx(children));
  else if (Array.isArray(children) && children.some((c) => typeof c === 'string')) {
    set('children', children.map((c) => (typeof c === 'string' ? tx(c) : c)));
  }
  if (typeof type === 'string') {
    for (const name of ATTRIBUTES) if (typeof props[name] === 'string') set(name, tx(props[name]));
  }
  return next;
}
