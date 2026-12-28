import { useEffect, useRef, useState } from "react";
import { createPdfiumEngine } from "@embedpdf/engines/pdfium-worker-engine";
import { PdfErrorCode } from "@embedpdf/models";
import wasmAddress from "@embedpdf/pdfium/pdfium.wasm?url";

import { useFailure } from "./preview_file.js";
import { useIsNear, usePages } from "./preview_pages.js";
import { Lines, PAPER_WIDTH } from "./preview_waiting.jsx";

const A4 = { width: 595, height: 842 };

/* All PDF files share one engine. It works in the background, because a page with many
 * lines takes a while. Without `fontFallback: null` it would load fonts from a server
 * on the internet. */
let engine;
const getEngine = () =>
  (engine ??= createPdfiumEngine(new URL(wasmAddress, window.location.href).href, {
    fontFallback: null,
  }));

let opened = 0;

function useDocument(content) {
  const [document, setDocument] = useState(null);
  const fail = useFailure();
  useEffect(() => {
    if (!content) return undefined;
    let isCurrent = true;
    opened += 1;
    const file = { id: `document-${opened}`, content };
    const opening = getEngine().openDocumentBuffer(file).toPromise();
    opening.then(
      (result) => isCurrent && setDocument(result),
      (error) => isCurrent && fail(error),
    );
    return () => {
      isCurrent = false;
      opening
        .then((result) => getEngine().closeDocument(result).toPromise())
        .catch(() => {});
    };
  }, [content, fail]);
  return document;
}

/* Draw a page, and return whether it is there. With a new zoom, the old picture stays
 * until the new one is ready. A page that is no longer needed leaves the queue. */
function useDrawing(canvas, document, page, width) {
  const [isDrawn, setIsDrawn] = useState(false);
  const fail = useFailure();
  useEffect(() => {
    if (!document) return undefined;
    let isCurrent = true;
    const drawing = getEngine().renderPageRaw(document, page, {
      scaleFactor: width / page.size.width,
      dpr: window.devicePixelRatio,
      withAnnotations: true,
    });
    const show = (picture) => {
      const target = canvas.current;
      target.width = picture.width;
      target.height = picture.height;
      target
        .getContext("2d")
        .putImageData(new ImageData(picture.data, picture.width), 0, 0);
      setIsDrawn(true);
    };
    drawing.toPromise().then(
      (picture) => isCurrent && show(picture),
      (error) => isCurrent && fail(error),
    );
    return () => {
      isCurrent = false;
      drawing.abort({ code: PdfErrorCode.Cancelled, message: "Not needed" });
    };
  }, [canvas, document, page, width, fail]);
  return isDrawn;
}

function Picture({ document, page, width, name, lines, opening }) {
  const canvas = useRef(null);
  const isDrawn = useDrawing(canvas, document, page, width);
  return (
    <>
      <canvas ref={canvas} role="img" aria-label={name} hidden={!isDrawn} />
      {!isDrawn && <Lines label={document ? undefined : opening}>{lines}</Lines>}
    </>
  );
}

/* White paper of the right size. Only a page near the view gets its picture. */
function Sheet({ zoom, view, ...props }) {
  const sheet = useRef(null);
  const isNear = useIsNear(sheet, view);
  const { size } = props.page;
  return (
    <div
      className="rw-paper"
      ref={sheet}
      style={{
        width: `${zoom}%`,
        maxWidth: props.width,
        aspectRatio: `${size.width} / ${size.height}`,
      }}
    >
      {isNear && <Picture {...props} />}
    </div>
  );
}

export default function Pdf({ content, name, zoom, lines, opening, ...reading }) {
  const document = useDocument(content);
  const [pages, view] = usePages(".rw-paper", reading);
  // Until the file is open, one empty sheet stands for the page that comes.
  const shown = document?.pages ?? [{ index: reading.page - 1, size: A4 }];
  return (
    <div className="rw-pages" ref={pages}>
      {shown.map((page) => (
        <Sheet
          key={page.index}
          document={document}
          page={page}
          width={(PAPER_WIDTH * zoom) / 100}
          zoom={zoom}
          name={`${name}, ${page.index + 1}`}
          view={view}
          lines={lines}
          opening={opening}
        />
      ))}
    </div>
  );
}
