import {t} from '../../lib/i18n';
import {MOUSE_KEYS, keyLayoutRows} from '../../lib/keyLayout';

/**
 * The overlay's panel, where a click takes a key off it or puts it back
 * (#258). The last key cannot go, since an empty panel is never what was meant.
 */
export function KeyPicker({
  hidden,
  layout,
  view,
  onChange,
}: {
  hidden: string[];
  /** Which keyboard the labels are for. QWERTY when unset. */
  layout?: string;
  /** How much of the keyboard the panel shows: compact or full. */
  view?: string;
  onChange: (next: string[]) => void;
}) {
  const rows = keyLayoutRows(layout, view ?? 'full');
  const shown = [...rows.flat().flatMap(([id]) => (id ? [id] : [])), ...MOUSE_KEYS.map(([id]) => id)];
  const lastOne = shown.filter(id => !hidden.includes(id)).length <= 1;
  return (
    <div className="key-picker" role="group" aria-label={t('settings.keyOverlayKeys')}>
      {rows.map((row, r) => (
        <div className="key-picker-row" key={r}>
          {row.map(([id, label, span], k) => {
            if (id === null) return <span key={k} style={{gridColumn: `span ${span * 2}`}} />;
            const on = !hidden.includes(id);
            return (
              <button
                key={k}
                type="button"
                className="key-picker-key"
                style={{gridColumn: `span ${span * 2}`}}
                aria-pressed={on}
                aria-label={label || t('settings.keySpace')}
                disabled={on && lastOne}
                onClick={() => onChange(on ? [...hidden, id] : hidden.filter(key => key !== id))}>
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
