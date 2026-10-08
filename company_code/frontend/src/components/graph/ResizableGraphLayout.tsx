import { useEffect, useRef, useState } from "react";
import type { CSSProperties, ReactNode } from "react";

const MIN_PANEL_WIDTH = 320;
const MAX_PANEL_WIDTH = 640;
const DEFAULT_PANEL_WIDTH = 440;

/** Keep space for the graph while resizing the chat dock with pointer or keyboard. */
export function ResizableGraphLayout({ graph, dock }: { graph: ReactNode; dock: ReactNode }) {
  const layoutRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(DEFAULT_PANEL_WIDTH);
  const [maximum, setMaximum] = useState(MAX_PANEL_WIDTH);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    const element = layoutRef.current;
    if (!element) return;
    const observer = new ResizeObserver(() => {
      const limit = Math.max(MIN_PANEL_WIDTH, Math.min(MAX_PANEL_WIDTH, element.clientWidth - 372));
      setMaximum(limit);
      setWidth(current => Math.min(current, limit));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const resize = (next: number) => setWidth(Math.max(MIN_PANEL_WIDTH, Math.min(maximum, next)));

  return <div className="graph-chat-layout" ref={layoutRef} data-resizing={dragging}
    style={{ "--graph-chat-width": `${width}px` } as CSSProperties}>
    {graph}
    <div className="graph-chat-divider" role="separator" tabIndex={0}
      aria-label="Resize graph and chat panels" aria-orientation="vertical"
      aria-valuemin={MIN_PANEL_WIDTH} aria-valuemax={maximum} aria-valuenow={Math.round(width)}
      onPointerDown={event => { event.currentTarget.setPointerCapture(event.pointerId); setDragging(true); }}
      onPointerMove={event => {
        if (event.currentTarget.hasPointerCapture(event.pointerId) && layoutRef.current) {
          resize(layoutRef.current.getBoundingClientRect().right - event.clientX - 6);
        }
      }}
      onPointerUp={event => { event.currentTarget.releasePointerCapture(event.pointerId); setDragging(false); }}
      onLostPointerCapture={() => setDragging(false)}
      onDoubleClick={() => resize(DEFAULT_PANEL_WIDTH)}
      onKeyDown={event => {
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
          event.preventDefault();
          resize(width + (event.key === "ArrowLeft" ? 20 : -20));
        } else if (event.key === "Home" || event.key === "End") {
          event.preventDefault();
          resize(event.key === "Home" ? MIN_PANEL_WIDTH : maximum);
        }
      }}
    />
    {dock}
  </div>;
}
