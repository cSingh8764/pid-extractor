"use client";
// Shows the drawing with its tags highlighted. Scroll to zoom, drag to move.
import { useCallback, useEffect, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { pictureUrl, type Box, type Drawing, type Tag } from "@/lib/api";

type View = { x: number; y: number; scale: number };
type Props = {
  drawing: Drawing;
  tags: Tag[];
  selected: number | null;
  focus: { tag: Box } | null; // set when the drawing should move to a tag
  adding: boolean; // true while the person is drawing a box for a new tag
  newBox: Box | null;
  onSelect: (id: number | null) => void;
  onBox: (box: Box) => void;
};

const keepBetween = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

export default function Viewer({ drawing, tags, selected, focus, adding, newBox, onSelect, onBox }: Props) {
  const frame = useRef<HTMLDivElement>(null);
  const press = useRef<{ x: number; y: number; view: View; moved: boolean } | null>(null);
  const [view, setView] = useState<View | null>(null);
  const [draft, setDraft] = useState<Box | null>(null);
  const { width, height } = drawing;

  const fit = useCallback(() => {
    const { clientWidth, clientHeight } = frame.current!;
    const scale = Math.min(clientWidth / width, clientHeight / height) * 0.97;
    setView({ scale, x: (clientWidth - width * scale) / 2, y: (clientHeight - height * scale) / 2 });
  }, [width, height]);

  // Zooms while keeping one point of the drawing still, such as the one under the mouse
  const zoom = useCallback((by: number, atX?: number, atY?: number) => {
    const { clientWidth, clientHeight } = frame.current!;
    const x = atX ?? clientWidth / 2;
    const y = atY ?? clientHeight / 2;
    setView((old) => {
      if (!old) return old;
      const scale = keepBetween(old.scale * by, 0.03, 8);
      const change = scale / old.scale;
      return { scale, x: x - (x - old.x) * change, y: y - (y - old.y) * change };
    });
  }, []);

  useEffect(fit, [fit]);

  // React can't stop the page from scrolling here, so the listener is added by hand
  useEffect(() => {
    const element = frame.current!;
    function onWheel(event: WheelEvent) {
      event.preventDefault();
      const { left, top } = element.getBoundingClientRect();
      zoom(Math.exp(-event.deltaY * 0.0015), event.clientX - left, event.clientY - top);
    }
    element.addEventListener("wheel", onWheel, { passive: false });
    return () => element.removeEventListener("wheel", onWheel);
  }, [zoom]);

  useEffect(() => {
    if (!focus) return;
    const { clientWidth, clientHeight } = frame.current!;
    const { left, top, right, bottom } = focus.tag;
    const size = Math.max(right - left, bottom - top);
    const scale = keepBetween((Math.min(clientWidth, clientHeight) * 0.3) / size, 0.1, 4);
    setView({
      scale,
      x: clientWidth / 2 - ((left + right) / 2) * scale,
      y: clientHeight / 2 - ((top + bottom) / 2) * scale,
    });
  }, [focus]);

  // Turns a position on the screen into a position on the drawing
  function onDrawing(event: PointerEvent) {
    const { left, top } = frame.current!.getBoundingClientRect();
    return {
      x: keepBetween((event.clientX - left - view!.x) / view!.scale, 0, width),
      y: keepBetween((event.clientY - top - view!.y) / view!.scale, 0, height),
    };
  }

  function onPointerDown(event: PointerEvent) {
    if (event.button !== 0 || !view) return;
    frame.current!.setPointerCapture(event.pointerId);
    press.current = { x: event.clientX, y: event.clientY, view, moved: false };
    if (adding) {
      const { x, y } = onDrawing(event);
      setDraft({ left: x, top: y, right: x, bottom: y });
    }
  }

  function onPointerMove(event: PointerEvent) {
    const start = press.current;
    if (!start) return;
    const moveX = event.clientX - start.x;
    const moveY = event.clientY - start.y;
    if (Math.hypot(moveX, moveY) > 4) start.moved = true;
    if (adding && draft) {
      const { x, y } = onDrawing(event);
      setDraft({ ...draft, right: x, bottom: y });
    } else if (start.moved) {
      setView({ ...start.view, x: start.view.x + moveX, y: start.view.y + moveY });
    }
  }

  function onPointerUp(event: PointerEvent) {
    const start = press.current;
    press.current = null;
    if (!start) return;
    if (adding && draft) {
      const box = {
        left: Math.floor(Math.min(draft.left, draft.right)),
        top: Math.floor(Math.min(draft.top, draft.bottom)),
        right: Math.min(width, Math.ceil(Math.max(draft.left, draft.right))),
        bottom: Math.min(height, Math.ceil(Math.max(draft.top, draft.bottom))),
      };
      setDraft(null);
      if (start.moved) onBox(box);
    } else if (!start.moved) {
      const { x, y } = onDrawing(event);
      const near = 6 / view!.scale; // makes small tags easier to click
      const hit = tags.find((tag) => x >= tag.left - near && x <= tag.right + near && y >= tag.top - near && y <= tag.bottom + near);
      onSelect(hit?.id ?? null);
    }
  }

  const drawn = draft ?? newBox;
  return (
    <div className="viewer">
      <div
        ref={frame} className={adding ? "frame adding" : "frame"}
        onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp}
        onPointerCancel={() => { press.current = null; setDraft(null); }}
      >
        <div
          className="sheet"
          style={{
            width, height, visibility: view ? "visible" : "hidden",
            transform: view ? `translate(${view.x}px, ${view.y}px) scale(${view.scale})` : undefined,
            "--pixel": `${1 / (view?.scale ?? 1)}px`,
          } as CSSProperties}
        >
          <img src={pictureUrl(drawing.id)} width={width} height={height} alt={drawing.name} draggable={false} />
          <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true">
            {tags.map((tag) => (
              <rect
                key={tag.id} className={`mark ${tag.status} ${tag.id === selected ? "selected" : ""}`}
                x={tag.left - 3} y={tag.top - 3} width={tag.right - tag.left + 6} height={tag.bottom - tag.top + 6}
              />
            ))}
            {drawn && (
              <rect
                className="mark draft" x={Math.min(drawn.left, drawn.right)} y={Math.min(drawn.top, drawn.bottom)}
                width={Math.abs(drawn.right - drawn.left)} height={Math.abs(drawn.bottom - drawn.top)}
              />
            )}
          </svg>
        </div>
      </div>
      <div className="zoom">
        <button onClick={() => zoom(1.4)} aria-label="Zoom in">+</button>
        <button onClick={() => zoom(1 / 1.4)} aria-label="Zoom out">−</button>
        <button onClick={fit}>Fit</button>
      </div>
    </div>
  );
}
