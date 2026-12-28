import { useEffect, useState } from "react";
import {
  DocxEditorViewer,
  setWasmSource,
  useDocxEditor,
} from "@extend-ai/react-docx";
import wasmAddress from "@extend-ai/react-docx/docx_wasm_bg.wasm?url";

import { useWidth } from "./preview_file.js";

setWasmSource(wasmAddress);

const PAGE_WIDTH = 816;

export default function Word({ content, name, zoom, wait }) {
  const editor = useDocxEditor({ initialFileName: name });
  const [element, width] = useWidth();
  const [isRead, setIsRead] = useState(false);
  const scale = (Math.min(1, width / PAGE_WIDTH) * zoom) / 100;

  useEffect(() => {
    editor.importDocxFile(new File([content], name)).finally(() => setIsRead(true));
    // The editor is a new object after each step, but its functions do the same.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [content, name]);

  if (editor.importError) throw editor.importError;
  return (
    <div className="rw-paper-fill" ref={element}>
      {!isRead && wait}
      {isRead && width > 0 && (
        <div style={{ zoom: scale }}>
          <DocxEditorViewer
            editor={editor}
            mode="read-only"
            pageVirtualization={{ zoomScale: scale }}
            pageBackgroundColor="white"
            pageGapBackgroundColor="var(--rw-preview-ground)"
          />
        </div>
      )}
    </div>
  );
}
