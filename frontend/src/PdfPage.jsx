import { useEffect, useRef } from "react";
import * as pdfjsLib from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

pdfjsLib.GlobalWorkerOptions.workerSrc = workerUrl;

export default function PdfPage({ url, page }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    async function render() {
      if (!url || !canvasRef.current) return;
      const pdf = await pdfjsLib.getDocument({ url, withCredentials: true }).promise;
      const pdfPage = await pdf.getPage(page);
      const viewport = pdfPage.getViewport({ scale: 1.4 });
      const canvas = canvasRef.current;
      const ctx = canvas.getContext("2d");
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      if (!cancelled) {
        await pdfPage.render({ canvasContext: ctx, viewport }).promise;
      }
    }
    render().catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [url, page]);

  return <canvas ref={canvasRef} className="pdf-page" />;
}
