import { useEffect, useLayoutEffect, useRef, useState } from "react";
import env from "$/env.json";
import { getBackendURL } from "$/utils/state";

/* The address of a REST route. In development the backend has its own port. */
function backendAddress(route) {
  const url = getBackendURL(env.PING);
  url.pathname = url.pathname.replace(/\/ping\/?$/, "") + route;
  return url;
}

/* Get the bytes of a file, or null while they are on their way.
 *
 * A failure is thrown while drawing, so the boundary around the preview shows it.
 */
export function useFile(address) {
  const [content, setContent] = useState(null);
  const fail = useFailure();
  useEffect(() => {
    const request = new AbortController();
    fetch(backendAddress(address), {
      credentials: "include",
      signal: request.signal,
    })
      .then((answer) => {
        if (!answer.ok) throw new Error(`The file has the status ${answer.status}`);
        return answer.arrayBuffer();
      })
      .then(setContent)
      .catch((error) => request.signal.aborted || fail(error));
    return () => request.abort();
  }, [address, fail]);
  return content;
}

/* Return a function that hands an error of a promise to the boundary. */
export function useFailure() {
  const [error, setError] = useState(null);
  if (error) throw error;
  return setError;
}

/* The address of a picture that is only in the memory of the browser. */
export function usePicture(blob) {
  const [address, setAddress] = useState("");
  useEffect(() => {
    if (!blob) return undefined;
    const created = URL.createObjectURL(blob);
    setAddress(created);
    return () => URL.revokeObjectURL(created);
  }, [blob]);
  return address;
}

/* The width of an element, for viewers that do not fit their page to it. */
export function useWidth() {
  const element = useRef(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) =>
      setWidth(entry.contentRect.width),
    );
    observer.observe(element.current);
    return () => observer.disconnect();
  }, []);
  return [element, width];
}
