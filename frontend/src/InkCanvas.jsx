import { useEffect, useRef, useState } from "react";
import { getStroke } from "perfect-freehand";

function outline(points, size) {
  const stroke = getStroke(points, { size, thinning: 0.55, smoothing: 0.6, streamline: 0.4 });
  if (!stroke.length) return "";
  return stroke.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x} ${y}`).join(" ") + " Z";
}

export default function InkCanvas({ pageKey, ink, onChange, readOnly, background }) {
  const wrapRef = useRef(null);
  const canvasRef = useRef(null);
  const drawing = useRef(null);
  const pointers = useRef(new Map());
  const penSeen = useRef(false);
  const [tool, setTool] = useState("pen");
  const [color, setColor] = useState("#17233b");
  const [size, setSize] = useState(4);
  const [mode, setMode] = useState("draw");
  const [view, setView] = useState({ scale: 1, x: 0, y: 0 });
  const strokes = ink?.[pageKey] || [];

  useEffect(() => {
    const prevent = (event) => event.preventDefault();
    document.addEventListener("gesturestart", prevent);
    return () => document.removeEventListener("gesturestart", prevent);
  }, []);

  useEffect(() => {
    redraw();
  }, [strokes, view, background]);

  function pageStrokes() {
    return ink?.[pageKey] || [];
  }

  function commit(nextStrokes) {
    onChange({ ...(ink || {}), [pageKey]: nextStrokes });
  }

  function redraw() {
    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;
    const rect = wrap.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    canvas.style.width = `${rect.width}px`;
    canvas.style.height = `${rect.height}px`;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, rect.width, rect.height);
    ctx.save();
    ctx.translate(view.x, view.y);
    ctx.scale(view.scale, view.scale);
    for (const stroke of pageStrokes()) {
      const pts = stroke.points.map((p) => [p[0] * rect.width, p[1] * rect.height, p[2] ?? 0.5]);
      ctx.fillStyle = stroke.tool === "eraser" ? "#fffdf8" : stroke.color;
      ctx.fill(new Path2D(outline(pts, stroke.size)));
    }
    if (drawing.current) {
      const pts = drawing.current.points.map((p) => [p[0] * rect.width, p[1] * rect.height, p[2] ?? 0.5]);
      ctx.fillStyle = drawing.current.tool === "eraser" ? "#fffdf8" : drawing.current.color;
      ctx.fill(new Path2D(outline(pts, drawing.current.size)));
    }
    ctx.restore();
  }

  function localPoint(event) {
    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left - view.x) / view.scale / rect.width;
    const y = (event.clientY - rect.top - view.y) / view.scale / rect.height;
    const pressure = event.pressure && event.pressure > 0 ? event.pressure : 0.5;
    return [x, y, pressure];
  }

  function isPalm(event) {
    if (event.pointerType === "pen") {
      penSeen.current = true;
      return false;
    }
    if (event.pointerType === "touch" && penSeen.current && mode === "draw") {
      return true;
    }
    return false;
  }

  function onPointerDown(event) {
    event.preventDefault();
    canvasRef.current.setPointerCapture(event.pointerId);
    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (pointers.current.size === 2) {
      drawing.current = null;
      return;
    }
    if (readOnly) return;
    if (isPalm(event)) return;
    if (mode === "pan" || (event.pointerType === "touch" && event.buttons === 0 && mode === "pan")) {
      return;
    }
    if (mode === "pan") return;
    drawing.current = {
      tool,
      color,
      size: tool === "eraser" ? size * 3 : size,
      points: [localPoint(event)],
    };
    redraw();
  }

  function onPointerMove(event) {
    event.preventDefault();
    const prev = pointers.current.get(event.pointerId);
    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (pointers.current.size === 2) {
      const pts = [...pointers.current.values()];
      if (prev) {
        const dx = event.clientX - prev.x;
        const dy = event.clientY - prev.y;
        setView((v) => ({ ...v, x: v.x + dx / 2, y: v.y + dy / 2 }));
      }
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      if (!wrapRef.current._pinch) wrapRef.current._pinch = dist;
      else {
        const factor = dist / wrapRef.current._pinch;
        wrapRef.current._pinch = dist;
        setView((v) => ({ ...v, scale: Math.min(3, Math.max(0.7, v.scale * factor)) }));
      }
      return;
    }
    if (mode === "pan" && prev) {
      setView((v) => ({ ...v, x: v.x + (event.clientX - prev.x), y: v.y + (event.clientY - prev.y) }));
      return;
    }
    if (!drawing.current || readOnly) return;
    const events = event.getCoalescedEvents ? event.getCoalescedEvents() : [event];
    for (const item of events) drawing.current.points.push(localPoint(item));
    redraw();
  }

  function onPointerUp(event) {
    event.preventDefault();
    pointers.current.delete(event.pointerId);
    if (pointers.current.size < 2 && wrapRef.current) wrapRef.current._pinch = null;
    if (event.pointerType === "pen") {
      setTimeout(() => {
        penSeen.current = false;
      }, 400);
    }
    if (drawing.current && drawing.current.points.length) {
      commit([...pageStrokes(), drawing.current]);
    }
    drawing.current = null;
    redraw();
  }

  return (
    <div className="ink-shell">
      {!readOnly && (
        <div className="ink-toolbar" role="toolbar" aria-label="필기 도구">
          <button type="button" className={tool === "pen" && mode === "draw" ? "on" : ""} onClick={() => { setTool("pen"); setMode("draw"); }}>펜</button>
          <button type="button" className={tool === "eraser" ? "on" : ""} onClick={() => { setTool("eraser"); setMode("draw"); }}>지우개</button>
          <button type="button" onClick={() => commit(pageStrokes().slice(0, -1))}>되돌리기</button>
          <button type="button" className={mode === "pan" ? "on" : ""} onClick={() => setMode(mode === "pan" ? "draw" : "pan")}>이동</button>
          <button type="button" onClick={() => setView((v) => ({ ...v, scale: Math.min(3, v.scale + 0.2) }))}>확대</button>
          <button type="button" onClick={() => setView((v) => ({ ...v, scale: Math.max(0.7, v.scale - 0.2) }))}>축소</button>
          <label>색<input type="color" value={color} onChange={(e) => setColor(e.target.value)} /></label>
          <label>굵기<input type="range" min="2" max="14" value={size} onChange={(e) => setSize(Number(e.target.value))} /></label>
        </div>
      )}
      <div className="ink-stage" ref={wrapRef}>
        <div className="ink-bg" style={{ transform: `translate(${view.x}px, ${view.y}px) scale(${view.scale})` }}>
          {background}
        </div>
        <canvas
          ref={canvasRef}
          className="ink-canvas"
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
        />
      </div>
    </div>
  );
}
