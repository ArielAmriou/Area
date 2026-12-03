"use client";

import { useRef, useState, type ComponentProps } from "react";

const positions = new Map<string, { x: number; y: number }>();

export default function DraggableButton({
  dragId,
  onClick,
  style,
  ...props
}: ComponentProps<"button"> & { dragId: string }) {
  const [pos, setPos] = useState(() => positions.get(dragId) ?? { x: 0, y: 0 });
  const start = useRef<{ mx: number; my: number; x: number; y: number } | null>(null);
  const moved = useRef(false);

  return (
    <button
      {...props}
      style={{ ...style, transform: `translate(${pos.x}px, ${pos.y}px)`, touchAction: "none" }}
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        start.current = { mx: e.clientX, my: e.clientY, ...pos };
        moved.current = false;
      }}
      onPointerMove={(e) => {
        const s = start.current;
        if (!s) return;
        const dx = e.clientX - s.mx;
        const dy = e.clientY - s.my;
        if (Math.abs(dx) + Math.abs(dy) > 3) moved.current = true;
        const next = { x: s.x + dx, y: s.y + dy };
        positions.set(dragId, next);
        setPos(next);
      }}
      onPointerUp={() => {
        start.current = null;
      }}
      onClick={(e) => {
        if (moved.current) return;
        onClick?.(e);
      }}
    />
  );
}
