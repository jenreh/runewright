import { useMemo, useState } from "react";
import { ReactPptxViewer, setWasmSource } from "@extend-ai/react-pptx";
import "@extend-ai/react-pptx/styles.css";
import wasmAddress from "@extend-ai/react-pptx/pptx_wasm_bg.wasm?url";

import { useFailure, useWidth } from "./preview_file.js";
import { usePages } from "./preview_pages.js";

setWasmSource(wasmAddress);

export default function PowerPoint({ content, name, zoom, wait, ...reading }) {
  const source = useMemo(() => new Uint8Array(content), [content]);
  const [pages, view] = usePages("[data-rpv-list-item]", reading);
  const [element, width] = useWidth();
  const [isReady, setIsReady] = useState(false);
  const fail = useFailure();
  const virtualization = useMemo(() => ({ scrollElement: view }), [view]);
  return (
    <div className="rw-slides" ref={pages}>
      {!isReady && wait}
      <div ref={element}>
        {view && width > 0 && (
          <ReactPptxViewer
            source={source}
            aria-label={name}
            mode="continuous"
            virtualization={virtualization}
            // The viewer makes a slide as wide as the view with its padding.
            zoom={(zoom * width) / view.clientWidth}
            height="auto"
            // Its own message is only there in English.
            renderLoading={() => <></>}
            onReady={() => setIsReady(true)}
            onError={fail}
          />
        )}
      </div>
    </div>
  );
}
