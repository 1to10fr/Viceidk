import {t} from '../../lib/i18n';
import {MOUSE_KEYS, keyLayoutRows, rowColumns} from '../../lib/keyLayout';

/**
 * The overlay's panel, where a click takes a key off it or puts it back
 * (#258). The last key cannot go, since an empty panel is never what was meant.
 */
export function KeyPicker({
  hidden,
  layout,
  view,
  custom,
  onCustomChange,
  onChange,
}: {
  hidden: string[];
  /** Which keyboard the labels are for. QWERTY when unset. */
  layout?: string;
  /** How much of the keyboard the panel shows: compact or full. */
  view?: string;
  /** In the custom view: the keys the panel shows, picked from the whole keyboard. */
  custom?: string[];
  onCustomChange?: (next: string[]) => void;
  onChange: (next: string[]) => void;
}) {
  const isCustom = view === 'custom' && !!onCustomChange;
  const picked = custom ?? [];
  const rows = keyLayoutRows(layout, isCustom ? 'all' : (view ?? 'full'));
  const columns = rowColumns(rows);
  const shown = [...rows.flat().flatMap(([id]) => (id ? [id] : [])), ...MOUSE_KEYS.map(([id]) => id)];
  const lastOne = isCustom ? false : shown.filter(id => !hidden.includes(id)).length <= 1;
  return (
    <div className="key-picker" data-wide={isCustom || undefined} role="group" aria-label={t('settings.keyOverlayKeys')}>
      {rows.map((row, r) => (
        <div className="key-picker-row" key={r} style={{gridTemplateColumns: `repeat(${columns}, 1fr)`}}>
          {row.map(([id, label, span], k) => {
            if (id === null) return <span key={k} style={{gridColumn: `span ${span * 2}`}} />;
            const on = isCustom ? picked.includes(id) : !hidden.includes(id);
            const toggle = () =>
              isCustom
                ? onCustomChange?.(on ? picked.filter(key => key !== id) : [...picked, id])
                : onChange(on ? [...hidden, id] : hidden.filter(key => key !== id));
            return (
              <button
                key={k}
                type="button"
                className="key-picker-key"
                style={{gridColumn: `span ${span * 2}`}}
                aria-pressed={on}
                aria-label={label || t('settings.keySpace')}
                disabled={on && (isCustom ? picked.length <= 1 : lastOne)}
                onClick={toggle}>
                {label}
              </button>
            );
          })}
        </div>
      ))}
      <div className="key-picker-row">
        {MOUSE_KEYS.map(([id, label]) => {
          const on = !hidden.includes(id);
          return (
            <button
              key={id}
              type="button"
              className="key-picker-key"
              style={{gridColumn: 'span 3'}}
              aria-pressed={on}
              aria-label={label}
              disabled={on && lastOne}
              onClick={() => onChange(on ? [...hidden, id] : hidden.filter(key => key !== id))}>
              {id}
            </button>
          );
        })}
      </div>
    </div>
  );
}
