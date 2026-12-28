import { useEffect, useRef, useState } from "react";
import { HoverCard } from "@mantine/core";

// Shows the full name in a popover, but only while the name is cut. The part with
// the class rw-long-name is the one that is cut.
export function LongName({ name, className, children }) {
  const target = useRef(null);
  const [isCut, setIsCut] = useState(false);
  useEffect(() => {
    const shown = target.current.querySelector(".rw-long-name");
    const measure = () => setIsCut(shown.scrollHeight > shown.clientHeight + 1);
    const observer = new ResizeObserver(measure);
    observer.observe(shown);
    measure();
    return () => observer.disconnect();
  }, [name]);
  return (
    <HoverCard
      disabled={!isCut}
      interactive
      openDelay={300}
      position="bottom-start"
      role="tooltip"
    >
      <HoverCard.Target>
        <div ref={target} className={className}>
          {children}
        </div>
      </HoverCard.Target>
      <HoverCard.Dropdown className="rw-full-name" role="tooltip">
        {name}
      </HoverCard.Dropdown>
    </HoverCard>
  );
}
