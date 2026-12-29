import { Component, Suspense, lazy } from "react";

import { useFile } from "./preview_file.js";
import { WaitingPage } from "./preview_waiting.jsx";

/* Each viewer is loaded when the first document of its type is opened. */
const simple = (name) =>
  lazy(() => import("./preview_simple.jsx").then((all) => ({ default: all[name] })));

const VIEWS = {
  pdf: lazy(() => import("./preview_pdf.jsx")),
  word: lazy(() => import("./preview_word.jsx")),
  excel: lazy(() => import("./preview_excel.jsx")),
  powerpoint: lazy(() => import("./preview_powerpoint.jsx")),
  csv: simple("Text"),
  html: simple("WebPage"),
  image: simple("Picture"),
};

/* A damaged file must not take the whole page down with it. */
class Boundary extends Component {
  state = { hasFailed: false };

  static getDerivedStateFromError() {
    return { hasFailed: true };
  }

  render() {
    return this.state.hasFailed ? (
      <p className="rw-preview-note" role="alert">
        {this.props.message}
      </p>
    ) : (
      this.props.children
    );
  }
}

function Opened({ address, type, wait, ...props }) {
  const content = useFile(address);
  const View = VIEWS[type];
  // A PDF shows its white paper at once. The same paper gets the picture later.
  return content || type === "pdf" ? (
    // In here, the file can come while the viewer is still loading.
    <Suspense fallback={wait}>
      <View content={content} wait={wait} {...props} />
    </Suspense>
  ) : (
    wait
  );
}

/* `lines` is the picture of a page that is loading, and `opening` says it in words. */
export default function Preview({ address, failed, ...props }) {
  const wait = (
    <WaitingPage label={props.opening} zoom={props.zoom}>
      {props.lines}
    </WaitingPage>
  );
  // With a new key, nothing of the last document stays.
  return (
    <Boundary key={address} message={failed}>
      <Opened address={address} wait={wait} {...props} />
    </Boundary>
  );
}
