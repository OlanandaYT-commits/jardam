import { type PointerEvent, type ReactNode, useRef, useState } from "react";

import { t } from "../i18n";

interface Props {
  label: string;
  children: ReactNode;
}

const COLLAPSED_PX = 52;

/** Боковая панель: колонка слева на ноутбуке/десктопе и выдвижная шторка с ярлыком на телефоне. */
export function SidebarDrawer({ label, children }: Props) {
  const asideRef = useRef<HTMLElement>(null);
  const dragRef = useRef<{ startY: number; startH: number; maxH: number; moved: boolean } | null>(null);
  const [open, setOpen] = useState(true);
  const [dragHeight, setDragHeight] = useState<number | null>(null);

  const onPointerDown = (e: PointerEvent<HTMLButtonElement>) => {
    if (e.button !== 0 || !asideRef.current) return;
    const aside = asideRef.current;
    const parentH = aside.parentElement?.clientHeight || window.innerHeight;
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      startY: e.clientY,
      startH: aside.getBoundingClientRect().height,
      maxH: Math.round(parentH * 0.78),
      moved: false,
    };
  };

  const onPointerMove = (e: PointerEvent<HTMLButtonElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    const dy = drag.startY - e.clientY;
    if (Math.abs(dy) > 4) drag.moved = true;
    if (!drag.moved) return;
    const next = Math.max(COLLAPSED_PX, Math.min(drag.maxH, Math.round(drag.startH + dy)));
    setDragHeight(next);
  };

  const finishDrag = (e: PointerEvent<HTMLButtonElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    dragRef.current = null;
    if (e.currentTarget.hasPointerCapture(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
    const dy = drag.startY - e.clientY;
    setDragHeight(null);
    if (!drag.moved) {
      setOpen((prev) => !prev);
    } else if (dy > 32) {
      setOpen(true);
    } else if (dy < -32) {
      setOpen(false);
    } else {
      setOpen(drag.startH + dy > drag.maxH * 0.42);
    }
  };

  return (
    <aside
      ref={asideRef}
      className={["sidebar", open && "open", dragHeight !== null && "dragging"].filter(Boolean).join(" ")}
      style={dragHeight !== null ? { height: `${dragHeight}px` } : undefined}
    >
      <button
        type="button"
        className="drawer-handle"
        aria-expanded={open}
        aria-label={open ? t("Свернуть панель") : t("Потяните вверх или нажмите, чтобы открыть список")}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={finishDrag}
        onPointerCancel={finishDrag}
      >
        <span className="drawer-pill" aria-hidden="true" />
        <span className="drawer-label">{label}</span>
      </button>
      {children}
    </aside>
  );
}
