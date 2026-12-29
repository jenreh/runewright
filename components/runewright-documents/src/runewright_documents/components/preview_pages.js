import { useEffect, useLayoutEffect, useRef, useState } from "react";

const PAUSE = 120;
/* The space above the first page. */
const EDGE = 14;

/* Scroll through pages that stand one below the other.
 *
 * `sheets` is the selector of a page. If `turns` changes, the view goes to `page`.
 * `page` alone moves nothing, because it also is the late answer to scrolling.
 * `onScrollTo` gets the number of the page where the reader stops.
 *
 * Returns the ref for the element around the pages, and the element that scrolls.
 */
export function usePages(sheets, { page, turns, onScrollTo }) {
  const pages = useRef(null);
  const [view, setView] = useState(null);
  const send = useRef(onScrollTo);
  send.current = onScrollTo;

  useLayoutEffect(() => setView(pages.current.closest(".rw-preview-content")), []);

  useEffect(() => {
    if (!view) return undefined;
    // The open page, and which part of it is above the upper edge.
    let place = { index: page - 1, part: 0 };
    let sent = page;
    let ownScroll = null;
    let seenHeight = 0;
    let pause;
    const all = () => [...pages.current.querySelectorAll(sheets)];
    const edge = () => view.getBoundingClientRect().top + EDGE;

    const goToPlace = () => {
      seenHeight = pages.current.offsetHeight;
      const box = all()[place.index]?.getBoundingClientRect();
      if (!box) return;
      view.scrollTop += box.top + place.part * box.height - edge();
      ownScroll = view.scrollTop;
    };

    const follow = () => {
      if (view.scrollTop === ownScroll) return;
      // With a new zoom, the viewer of the slides scrolls by itself and misses the
      // place. The observer goes back to it, because the pages have another height.
      if (pages.current.offsetHeight !== seenHeight) return;
      ownScroll = null;
      const boxes = all().map((sheet) => sheet.getBoundingClientRect());
      const isAtEnd = view.scrollTop + view.clientHeight >= view.scrollHeight - 1;
      const line = edge() + view.clientHeight / 3;
      const index = isAtEnd
        ? boxes.length - 1
        : Math.max(0, boxes.findLastIndex((box) => box.top <= line));
      if (!boxes[index]) return;
      const { top, height } = boxes[index];
      place = { index, part: (edge() - top) / height };
      clearTimeout(pause);
      pause = setTimeout(() => {
        if (sent === index + 1) return;
        sent = index + 1;
        send.current(sent);
      }, PAUSE);
    };

    goToPlace();
    // The pages get another height with the zoom or a new width of the window.
    const observer = new ResizeObserver(goToPlace);
    observer.observe(pages.current);
    view.addEventListener("scroll", follow, { passive: true });
    return () => {
      clearTimeout(pause);
      observer.disconnect();
      view.removeEventListener("scroll", follow);
    };
    // Without `page`, because only `turns` moves the view.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, sheets, turns]);

  return [pages, view];
}

/* Whether an element is in the view, or at most one height of the view away. */
export function useIsNear(element, view) {
  const [isNear, setIsNear] = useState(false);
  useEffect(() => {
    if (!view) return undefined;
    const observer = new IntersectionObserver(
      (changes) => setIsNear(changes.at(-1).isIntersecting),
      { root: view, rootMargin: "100% 0px" },
    );
    observer.observe(element.current);
    return () => observer.disconnect();
  }, [element, view]);
  return isNear;
}
