import { useMemo } from "react";

const HEIGHT = 52;

/* A row of bars. A higher bar means that more was found there. In a long document
 * each bar stands for several pages, and a click still opens every single page.
 *
 * `places` is how many bars fit into the width. A short document has fewer bars
 * than places, so its bars do not get too wide. `page` is 0 if the document is not
 * the open one.
 */
export function PageMap({ pages, bars, places, width, page, label, onOpen }) {
  const [ticks, lines] = useMemo(() => {
    const at = (index) => index + 0.5;
    return [
      bars.map((_, i) => `M${at(i)} 50 V52`).join(" "),
      bars
        .map((height, i) => (height ? `M${at(i)} 48 V${48 - height}` : ""))
        .join(" "),
    ];
  }, [bars]);

  const here = Math.floor(((page - 1) * bars.length) / pages) + 0.5;

  const open = (number) => onOpen(Math.max(1, Math.min(pages, number)));

  const press = (event) => {
    // A click with the keyboard has no place on the map.
    if (event.detail === 0) return open(page || 1);
    const box = event.currentTarget.getBoundingClientRect();
    const bar = ((event.clientX - box.left) / box.width) * places;
    open(Math.ceil((bar * pages) / bars.length));
  };

  const turn = (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    open(page + step);
  };

  return (
    <button
      type="button"
      className="rw-page-map"
      aria-label={label}
      style={{ width }}
      onClick={press}
      onKeyDown={turn}
    >
      <svg
        aria-hidden="true"
        viewBox={`0 0 ${places} ${HEIGHT}`}
        preserveAspectRatio="none"
      >
        <path className="rw-page-map-ticks" d={ticks} />
        <path className="rw-page-map-bars" d={lines} />
        {page > 0 && (
          <path className="rw-page-map-here" d={`M${here} ${HEIGHT} V0`} />
        )}
      </svg>
    </button>
  );
}
