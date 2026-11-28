import {useEffect, useRef, type RefObject} from 'react';

import {t} from '../lib/i18n';
import {MOUSE_KEYS, keyLayoutRows, keysAt, normalizeKeyView, rowColumns, type KeyInterval} from '../lib/keyLayout';
import {useStore} from '../state/store';

/**
 * The keys kept beside a clip, drawn over the video in time with it (#209).
 *
 * Imperative on purpose, like the editor engine: it follows the video's own
 * clock every frame, and a React render per frame would cost more than the
 * twenty attributes it changes.
 */
export function KeyOverlay({
  video,
  intervals,
}: {
  video: RefObject<HTMLVideoElement | null>;
  intervals: KeyInterval[];
}) {
  const root = useRef<HTMLDivElement>(null);
  const {state} = useStore();
  const hidden = (state.config?.overlay?.keys_hidden ?? []) as string[];
  // Which keyboard the labels are for, from Settings. QWERTY when unset.
  const layout = state.config?.overlay?.keys_layout;
  // How much of the keyboard to draw, and whether any mouse button is wanted.
  const view = normalizeKeyView(state.config?.overlay?.keys_view);
  const rows = keyLayoutRows(layout, view, state.config?.overlay?.keys_custom);
  const columns = rowColumns(rows);
  const mouseShown = MOUSE_KEYS.some(([id]) => !hidden.includes(id));

  useEffect(() => {
    let frame = 0;
    const tick = () => {
      const el = video.current;
      const panel = root.current;
      if (el && panel) {
        const held = keysAt(intervals, el.currentTime);
        for (const cap of panel.querySelectorAll<HTMLElement>('[data-key]')) {
          const down = held.has(cap.dataset.key ?? '');
          if (down !== cap.hasAttribute('data-down')) cap.toggleAttribute('data-down', down);
        }
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [video, intervals]);

  return (
    <div
      className="key-overlay"
      data-view={view}
      style={{'--key-cols': columns} as React.CSSProperties}
      ref={root}
      aria-label={t('viewer.keysAria')}
      role="img">
      {rows.map((row, r) => (
        <div className="key-overlay-row" key={r}>
          {row.map(([id, label, span], k) =>
            id === null || hidden.includes(id) ? (
              <span key={k} style={{gridColumn: `span ${span * 2}`}} />
            ) : (
              <span key={k} className="key-cap" data-key={id} style={{gridColumn: `span ${span * 2}`}}>
                {label}
              </span>
            ),
          )}
        </div>
      ))}
      {mouseShown ? (
        <div className="key-overlay-mouse">
          {MOUSE_KEYS.map(([id]) =>
            hidden.includes(id) ? (
              <span key={id} />
            ) : (
              <span key={id} className="key-cap" data-key={id}>
                {id}
              </span>
            ),
          )}
        </div>
      ) : null}
    </div>
  );
}
