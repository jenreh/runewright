import { useEffect, useMemo, useRef } from "react";

const TOP = 12;
/* How high each kind is on a page of 60 x 80, with the gap below it. */
const HEIGHTS = { p: 19, t: 24, f: 24 };
const SPACE = 67;

/* Leave out what does not fit. The most frequent kind gives way, so a table or a
 * figure is always visible, even on a page with much text. */
function fitting(kinds) {
  const shown = [...kinds];
  const count = (kind) => shown.filter((each) => each === kind).length;
  while (shown.reduce((sum, kind) => sum + HEIGHTS[kind], 0) > SPACE) {
    const most = ["p", "t", "f"].reduce((a, b) => (count(b) > count(a) ? b : a));
    shown.splice(shown.lastIndexOf(most), 1);
  }
  return shown;
}

/* Draw what is on a page as two paths: the lines of text, and the boxes. */
function draw(kinds) {
  const lines = kinds ? ["M8 6 H36"] : [];
  const boxes = [];
  let y = TOP;
  for (const kind of fitting(kinds)) {
    if (kind === "p") {
      lines.push(`M8 ${y + 2} H52 M8 ${y + 7} H48 M8 ${y + 12} H40`);
    } else {
      boxes.push(`M8 ${y} H52 V${y + 18} H8 Z`);
      boxes.push(
        kind === "t"
          ? `M8 ${y + 6} H52 M8 ${y + 12} H52 M22 ${y} V${y + 18}`
          : `M8 ${y + 18} L24 ${y + 7} L34 ${y + 14} L42 ${y + 9} L52 ${y + 18}`,
      );
    }
    y += HEIGHTS[kind];
  }
  return [lines.join(" "), boxes.join(" ")];
}

/* All pages of a document as small pictures, one below the other.
 *
 * `kinds` has a text for each page with one letter for each record: p passage,
 * t table, f figure. `document` is the id of the document. `pageLabel` has the
 * place {number}.
 */
export function PageStrip({ kinds, document, page, label, pageLabel, onOpen }) {
  const strip = useRef(null);
  const drawings = useMemo(() => kinds.map(draw), [kinds]);

  useEffect(() => {
    // Not scrollIntoView, because that also moves everything around the strip.
    const sketch = strip.current.children[page - 1];
    if (!sketch) return;
    const [outer, inner] = [strip.current, sketch].map((it) =>
      it.getBoundingClientRect(),
    );
    if (inner.top < outer.top || inner.bottom > outer.bottom) {
      strip.current.scrollTop +=
        inner.top - outer.top - (outer.height - inner.height) / 2;
    }
  }, [document, page, kinds.length]);

  const turn = (event) => {
    const target = {
      ArrowUp: page - 1,
      ArrowDown: page + 1,
      Home: 1,
      End: kinds.length,
    }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    const sketch = strip.current.children[target - 1];
    if (!sketch) return;
    sketch.focus({ preventScroll: true });
    onOpen(target);
  };

  return (
    <nav className="rw-sketches" aria-label={label} ref={strip} onKeyDown={turn}>
      {drawings.map(([lines, boxes], index) => {
        const number = index + 1;
        return (
          <button
            key={number}
            type="button"
            className="rw-sketch"
            aria-label={pageLabel.replace("{number}", number)}
            aria-pressed={number === page}
            tabIndex={number === page ? 0 : -1}
            onClick={() => onOpen(number)}
          >
            <svg aria-hidden="true" viewBox="0 0 60 80">
              <path className="rw-sketch-lines" d={lines} />
              <path className="rw-sketch-boxes" d={boxes} />
            </svg>
            {number}
          </button>
        );
      })}
    </nav>
  );
}
