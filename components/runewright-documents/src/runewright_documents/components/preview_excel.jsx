import { useEffect } from "react";
import {
  XlsxViewer,
  XlsxViewerProvider,
  setWasmSource,
  useXlsxViewer,
} from "@extend-ai/react-xlsx";
import wasmAddress from "@extend-ai/react-xlsx/duke_sheets_wasm_bg.wasm?url";

setWasmSource(wasmAddress);

/* The viewer has its sheets only in its own toolbar, which edits the file too. */
function SheetNames() {
  const { tabs, activeTabIndex, setActiveTabIndex } = useXlsxViewer();
  if (tabs.length < 2) return null;
  return (
    <div className="rw-sheets">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          type="button"
          aria-pressed={tab.index === activeTabIndex}
          onClick={() => setActiveTabIndex(tab.index)}
        >
          {tab.name}
        </button>
      ))}
    </div>
  );
}

function Sheet({ name, zoom, wait }) {
  const { setZoomScale } = useXlsxViewer();
  // The library counts in percent too.
  useEffect(() => setZoomScale(zoom), [setZoomScale, zoom]);
  return <XlsxViewer aria-label={name} toolbar={null} loadingState={wait} />;
}

export default function Excel({ content, name, zoom, isDark, wait }) {
  return (
    <div className="rw-paper-fill rw-workbook">
      <XlsxViewerProvider file={content} fileName={name} readOnly isDark={isDark}>
        <SheetNames />
        <Sheet name={name} zoom={zoom} wait={wait} />
      </XlsxViewerProvider>
    </div>
  );
}
