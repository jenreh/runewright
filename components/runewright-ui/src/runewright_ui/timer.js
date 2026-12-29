import { useEffect, useRef } from "react";

// Calls onTick again and again while the page is open. It shows nothing.
export function Timer({ seconds, onTick }) {
  const latest = useRef(onTick);
  useEffect(() => {
    latest.current = onTick;
  });
  useEffect(() => {
    const timer = setInterval(() => latest.current(), seconds * 1000);
    return () => clearInterval(timer);
  }, [seconds]);
  return null;
}
