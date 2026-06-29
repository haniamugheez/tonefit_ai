/**
 * Phase C — occlusion mask hook.
 *
 * Produces a per-frame person segmentation mask (via ML Kit selfie
 * segmentation) so the garment can be hidden where the user's arms/hands are
 * in front of the torso — mirroring the backend's apply_occlusion, which
 * subtracts the person/skin mask from the garment alpha.
 *
 * Integration: feed the returned mask into the Skia draw of the garment so the
 * garment's alpha is multiplied by (1 - personMaskInFront). In practice you
 * render the garment, then redraw the segmented person pixels on top, or use a
 * Skia BlendMode/MaskFilter with the mask as a shader.
 *
 * This is a reference hook — wire `segmentFrame` to your chosen ML Kit plugin.
 */

import { useRef } from 'react';

export type Mask = {
  width: number;
  height: number;
  /** 0..1 confidence that each pixel is the person (row-major). */
  data: Float32Array;
};

/**
 * Returns a callback you call inside the frame processor with the current
 * frame; it yields the latest person mask (or null while warming up).
 */
export function useOcclusionMask() {
  const last = useRef<Mask | null>(null);

  function update(frame: unknown): Mask | null {
    // TODO: call ML Kit selfie segmentation on `frame`, e.g.:
    //   const seg = SelfieSegmentation.process(frame);
    //   last.current = { width: seg.w, height: seg.h, data: seg.confidences };
    // Threshold/feather the mask before use to soften edges.
    return last.current;
  }

  return { update, current: () => last.current };
}

/**
 * Apply occlusion to a garment alpha buffer (CPU reference; on-device prefer a
 * Skia shader). For each garment pixel, if the person mask says "person is here
 * and in front", drop the garment alpha — the same idea as the backend's
 * apply_occlusion(layer, person_mask, skin_mask).
 */
export function applyOcclusion(
  garmentAlpha: Uint8Array,
  mask: Mask,
  threshold = 0.6,
): Uint8Array {
  const out = new Uint8Array(garmentAlpha.length);
  for (let i = 0; i < garmentAlpha.length; i++) {
    const person = mask.data[i] ?? 0;
    out[i] = person >= threshold ? 0 : garmentAlpha[i];
  }
  return out;
}
