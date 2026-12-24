// Gives a canvas to the background worker (row-host.ts).
// iPhone Safari (seen on iOS 27) refuses some canvases that nothing has touched, with an InvalidStateError: on Tinker's page
// the last two pieces were missing on a first visit (KEV-556). It takes an identical new one at that same moment, so swap that in.

/** Returns the canvas that is on the page now, which may be a new copy, and the part the worker draws on. */
export function handOver(canvas: HTMLCanvasElement): { canvas: HTMLCanvasElement; drawn: OffscreenCanvas } {
  try {
    return { canvas, drawn: canvas.transferControlToOffscreen() };
  } catch {
    const copy = canvas.cloneNode() as HTMLCanvasElement;
    const drawn = copy.transferControlToOffscreen(); // before it goes on the page: if this fails too, the page is unchanged
    canvas.replaceWith(copy);
    return { canvas: copy, drawn };
  }
}
