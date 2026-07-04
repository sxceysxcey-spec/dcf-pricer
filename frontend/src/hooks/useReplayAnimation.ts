import { useEffect, useState } from "react";

/**
 * Returns `true` once it's safe to apply the "grown" CSS class for a
 * bar/needle animation. Resets to `false` whenever `dep` changes (new
 * data arrived) and flips back to `true` on the next frame, so the
 * transition replays instead of silently jumping to the new value.
 *
 * Under prefers-reduced-motion, stays `true` immediately - the final
 * state renders directly with no animated step in between.
 */
export function useReplayAnimation(dep: unknown, reducedMotion: boolean): boolean {
  const [grown, setGrown] = useState(reducedMotion);

  useEffect(() => {
    if (reducedMotion) {
      setGrown(true);
      return;
    }
    setGrown(false);
    let raf2 = 0;
    const raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(() => setGrown(true));
    });
    return () => {
      cancelAnimationFrame(raf1);
      cancelAnimationFrame(raf2);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dep, reducedMotion]);

  return grown;
}
