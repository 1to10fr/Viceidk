// Key layout shared by the settings picker and the clip viewer.
/**
 * The keyboard overlay's layout, the same one vice/keys.py draws on screen.
 * Rows of [key id, label, width in key units]; a null id is a gap.
 */
export const KEY_LAYOUT: Array<Array<[string | null, string, number]>> = [
  [[null, '', 0.5], ['1', '1', 1], ['2', '2', 1], ['3', '3', 1], ['4', '4', 1], ['5', '5', 1]],
  [['TAB', 'Tab', 1.5], ['Q', 'Q', 1], ['W', 'W', 1], ['E', 'E', 1], ['R', 'R', 1]],
  [['SHIFT', 'Shift', 1.5], ['A', 'A', 1], ['S', 'S', 1], ['D', 'D', 1], ['F', 'F', 1]],
  [['CTRL', 'Ctrl', 1.5], ['SPACE', '', 4]],
];

const fnKeys = (from: number, to: number): Array<[string, string, number]> =>
  Array.from({length: to - from + 1}, (_, i) => [`F${from + i}`, `F${from + i}`, 1]);
const letters = (chars: string): Array<[string, string, number]> =>
  chars.split('').map(c => [c, c, 1]);

/** The whole keyboard, for the custom view to pick from. The same as vice/keys.py. */
export const FULL_LAYOUT: typeof KEY_LAYOUT = [
  [['ESC', 'Esc', 1], [null, '', 1], ...fnKeys(1, 4), [null, '', 0.5], ...fnKeys(5, 8), [null, '', 0.5], ...fnKeys(9, 12)],
  [['GRAVE', '`', 1], ...letters('1234567890'), ['MINUS', '-', 1], ['EQUAL', '=', 1], ['BACKSPACE', 'Back', 2]],
  [['TAB', 'Tab', 1.5], ...letters('QWERTYUIOP'), ['LBRACE', '[', 1], ['RBRACE', ']', 1], ['BACKSLASH', '\\', 1.5]],
  [['CAPS', 'Caps', 1.5], ...letters('ASDFGHJKL'), ['SEMICOLON', ';', 1], ['APOSTROPHE', "'", 1], ['ENTER', 'Enter', 2.5]],
  [
    ['SHIFT', 'Shift', 2.5],
    ...letters('ZXCVBNM'),
    ['COMMA', ',', 1],
    ['DOT', '.', 1],
    ['SLASH', '/', 1],
    [null, '', 4],
    ['UP', '↑', 1],
  ],
  [
    ['CTRL', 'Ctrl', 1.5],
    ['SUPER', 'Win', 1.5],
    ['ALT', 'Alt', 1.5],
    ['SPACE', '', 6.5],
    [null, '', 4.5],
    ['LEFT', '←', 1],
    ['DOWN', '↓', 1],
    ['RIGHT', '→', 1],
  ],
];

/** The compact view: the movement keys and the space bar, packed together. */
export const COMPACT_LAYOUT: typeof KEY_LAYOUT = [
  [['Q', 'Q', 1], ['W', 'W', 1], ['E', 'E', 1]],
  [['A', 'A', 1], ['S', 'S', 1], ['D', 'D', 1]],
  [['SPACE', '', 3]],
];

/** Mouse buttons, shown beside the keys: id and the name used in Settings. */
export const MOUSE_KEYS = [
  ['LMB', 'Left click'],
  ['MMB', 'Wheel click'],
  ['RMB', 'Right click'],
] as const;
export const MOUSE_IDS: string[] = MOUSE_KEYS.map(([id]) => id);

/** How much of the keyboard the panel shows, the same as vice/keys.py. */
export const KEY_VIEWS = ['compact', 'full', 'custom'] as const;
export type KeyViewName = (typeof KEY_VIEWS)[number];
export const DEFAULT_KEY_VIEW: KeyViewName = 'compact';

/** How the panel is drawn, the same as vice/config.py. */
export const KEY_STYLES = ['outline', 'filled'] as const;
export type KeyStyleName = (typeof KEY_STYLES)[number];

export function normalizeKeyView(name: unknown): KeyViewName {
  const value = String(name ?? '').trim().toLowerCase();
  return (KEY_VIEWS as readonly string[]).includes(value) ? (value as KeyViewName) : DEFAULT_KEY_VIEW;
}

/** The keys of `keys` that are on the keyboard, once each. Mouse buttons are not. */
export function customKeyIds(keys: unknown): string[] {
  const valid = new Set(FULL_LAYOUT.flat().flatMap(([id]) => (id ? [id] : [])));
  const out: string[] = [];
  for (const key of Array.isArray(keys) ? keys : []) {
    const id = String(key).trim().toUpperCase();
    if (valid.has(id) && !out.includes(id)) out.push(id);
  }
  return out;
}

export function normalizeKeyStyle(name: unknown): KeyStyleName {
  const value = String(name ?? '').trim().toLowerCase();
  return (KEY_STYLES as readonly string[]).includes(value) ? (value as KeyStyleName) : 'outline';
}

/** Keyboards the panel can be labelled for, the same as vice/keys.py. */
export const KEY_LAYOUTS = ['qwerty', 'azerty'] as const;
export type KeyLayoutName = (typeof KEY_LAYOUTS)[number];
export const DEFAULT_KEY_LAYOUT: KeyLayoutName = 'qwerty';

/**
 * Labels that differ from KEY_LAYOUT's, by key id. Ids name the physical key,
 * so the same key lights up on either layout; only what is printed on it
 * changes. On AZERTY the Q, W and A keys print A, Z and Q. The number row
 * keeps 1 to 5, the names games and players use for those keys.
 */
const LAYOUT_LABELS: Record<KeyLayoutName, Record<string, string>> = {
  qwerty: {},
  azerty: {Q: 'A', W: 'Z', A: 'Q', Z: 'W'},
};

/** `name` when it is a known layout, the default otherwise. */
export function normalizeKeyLayout(name: unknown): KeyLayoutName {
  const value = String(name ?? '').trim().toLowerCase();
  return (KEY_LAYOUTS as readonly string[]).includes(value) ? (value as KeyLayoutName) : DEFAULT_KEY_LAYOUT;
}

/** KEY_LAYOUT (or the compact one) with the labels of layout `name`. Same keys, same widths. */
export function keyLayoutRows(name: unknown, view?: unknown, custom?: unknown): typeof KEY_LAYOUT {
  const labels = LAYOUT_LABELS[normalizeKeyLayout(name)];
  // 'all' is the whole keyboard, which the custom picker shows.
  const which = view === 'all' ? 'all' : view === undefined ? 'full' : normalizeKeyView(view);
  const picked = which === 'custom' ? customKeyIds(custom) : [];
  let rows = which === 'all' ? FULL_LAYOUT : KEY_LAYOUT;
  if (which === 'compact' || (which === 'custom' && picked.length === 0)) rows = COMPACT_LAYOUT;
  else if (which === 'custom') {
    // The picked keys of the full keyboard, packed to the left.
    rows = FULL_LAYOUT.map(row => row.filter(([id]) => id !== null && picked.includes(id))).filter(
      row => row.length > 0,
    ) as typeof KEY_LAYOUT;
  }
  return rows.map(row =>
    row.map(([id, label, span]): [string | null, string, number] => [
      id,
      id !== null && labels[id] !== undefined ? labels[id] : label,
      span,
    ]),
  );
}

export type KeyInterval = [number, number, string];

/** Keys held at `time`, from intervals sorted by start. */
export function keysAt(intervals: KeyInterval[], time: number): Set<string> {
  const held = new Set<string>();
  for (const [from, to, key] of intervals) {
    if (from > time) break;
    if (time < to) held.add(key);
  }
  return held;
}

/** Grid columns a set of rows needs: two per key unit, for the widest row. */
export function rowColumns(rows: typeof KEY_LAYOUT): number {
  return Math.max(1, ...rows.map(row => Math.round(row.reduce((sum, [, , span]) => sum + span, 0) * 2)));
}
