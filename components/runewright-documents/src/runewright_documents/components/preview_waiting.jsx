export const PAPER_WIDTH = 540;

/* Gray lines on a page that is not there yet. `label` is for screen readers. */
export function Lines({ label, children }) {
  return (
    <div className="rw-paper-lines" role={label && "status"} aria-label={label}>
      {children}
    </div>
  );
}

/* An empty page with these lines. It is as large as a real one, so nothing jumps. */
export function WaitingPage({ label, zoom, children }) {
  return (
    <div
      className="rw-paper rw-paper-page"
      style={{ width: `${zoom}%`, maxWidth: (PAPER_WIDTH * zoom) / 100 }}
    >
      <Lines label={label}>{children}</Lines>
    </div>
  );
}
