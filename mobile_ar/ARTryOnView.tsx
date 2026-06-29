/**
 * ToneFit — live AR try-on view (React Native, CPU / mobile-GPU only).
 *
 * REFERENCE IMPLEMENTATION. Paste into your RN app and wire to your camera
 * permission flow + navigation. Requires:
 *   react-native-vision-camera, react-native-skia, an ML Kit Pose frame
 *   processor plugin, and (Phase C) ML Kit selfie segmentation.
 *
 * Flow: live camera frame -> on-device pose landmarks -> EMA smoothing ->
 * perspective-warp the garment cutout onto shoulders/hips with Skia -> draw.
 * The warp mirrors the backend's assemble_layer so results match the server.
 */

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import {
  Camera,
  useCameraDevice,
  useFrameProcessor,
} from 'react-native-vision-camera';
import { Canvas, Image as SkImage, useImage } from '@shopify/react-native-skia';
// Pose plugin API differs per package; adapt this import to the one you install.
import { useRunOnJS } from 'react-native-worklets-core';
import { detectPose } from 'react-native-vision-camera-pose-detection';

type Pt = { x: number; y: number };
type Landmarks = { lsh: Pt; rsh: Pt; lhip: Pt; rhip: Pt };

// MediaPipe / ML Kit landmark indices (same as the backend).
const L_SH = 11, R_SH = 12, L_HIP = 23, R_HIP = 24;

// Anchor constants — fetched from GET /tryon/asset/{id}; defaults match
// assemble_layer so the garment aligns on the body.
type Anchors = {
  shoulder_width_scale: number;
  hip_width_scale: number;
  length_scale: number;
  collar_lift: number;
};

interface Props {
  /** Presigned transparent garment PNG from GET /tryon/asset/{id}. */
  cutoutUrl: string;
  anchors: Anchors;
}

/** Exponential moving-average smoother to kill landmark jitter (Phase C). */
function useSmoother(alpha = 0.4) {
  const state = useRef<Record<string, Pt>>({});
  return (key: string, p: Pt): Pt => {
    const prev = state.current[key];
    const next = prev
      ? { x: alpha * p.x + (1 - alpha) * prev.x, y: alpha * p.y + (1 - alpha) * prev.y }
      : p;
    state.current[key] = next;
    return next;
  };
}

function widen(a: Pt, b: Pt, factor: number): [Pt, Pt] {
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  return [
    { x: mid.x + (a.x - mid.x) * factor, y: mid.y + (a.y - mid.y) * factor },
    { x: mid.x + (b.x - mid.x) * factor, y: mid.y + (b.y - mid.y) * factor },
  ];
}

/**
 * Compute the four destination corners (garment quad) from body landmarks,
 * mirroring the backend's assemble_layer widening/extension logic.
 */
function garmentQuad(lm: Landmarks, a: Anchors) {
  const [tl, tr] = widen(lm.lsh, lm.rsh, a.shoulder_width_scale);
  const [bl0, br0] = widen(lm.lhip, lm.rhip, a.hip_width_scale);
  const dropL = { x: bl0.x - tl.x, y: bl0.y - tl.y };
  const dropR = { x: br0.x - tr.x, y: br0.y - tr.y };
  const bl = { x: bl0.x + dropL.x * a.length_scale, y: bl0.y + dropL.y * a.length_scale };
  const br = { x: br0.x + dropR.x * a.length_scale, y: br0.y + dropR.y * a.length_scale };
  const top_l = { x: tl.x - dropL.x * a.collar_lift, y: tl.y - dropL.y * a.collar_lift };
  const top_r = { x: tr.x - dropR.x * a.collar_lift, y: tr.y - dropR.y * a.collar_lift };
  return { tl: top_l, tr: top_r, bl, br };
}

export default function ARTryOnView({ cutoutUrl, anchors }: Props) {
  const device = useCameraDevice('front');
  const garment = useImage(cutoutUrl);
  const smooth = useSmoother(0.4);
  const [quad, setQuad] = useState<ReturnType<typeof garmentQuad> | null>(null);

  // Receive landmarks from the frame processor (worklet) on the JS thread.
  const onPose = useRunOnJS((lmRaw: Landmarks) => {
    const lm: Landmarks = {
      lsh: smooth('lsh', lmRaw.lsh),
      rsh: smooth('rsh', lmRaw.rsh),
      lhip: smooth('lhip', lmRaw.lhip),
      rhip: smooth('rhip', lmRaw.rhip),
    };
    setQuad(garmentQuad(lm, anchors));
  }, [anchors]);

  const frameProcessor = useFrameProcessor((frame) => {
    'worklet';
    // detectPose returns normalized/pixel landmarks; adapt to your plugin.
    const pose = detectPose(frame);
    if (!pose) return;
    onPose({
      lsh: pose[L_SH],
      rsh: pose[R_SH],
      lhip: pose[L_HIP],
      rhip: pose[R_HIP],
    });
  }, [onPose]);

  // Skia draws the garment as a quad warped to the body each render.
  // (For brevity this shows the image; use an ImageShader + vertices/path to
  //  perspective-map the corners to quad.tl/tr/bl/br.)
  const dst = useMemo(() => quad, [quad]);

  if (!device) return <View style={styles.fill} />;

  return (
    <View style={styles.fill}>
      <Camera
        style={StyleSheet.absoluteFill}
        device={device}
        isActive
        frameProcessor={frameProcessor}
      />
      <Canvas style={StyleSheet.absoluteFill} pointerEvents="none">
        {garment && dst && (
          <SkImage
            image={garment}
            x={dst.tl.x}
            y={dst.tl.y}
            width={Math.hypot(dst.tr.x - dst.tl.x, dst.tr.y - dst.tl.y)}
            height={Math.hypot(dst.bl.x - dst.tl.x, dst.bl.y - dst.tl.y)}
            fit="fill"
          />
        )}
      </Canvas>
    </View>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1, backgroundColor: '#000' } });

/*
 * PHASE C TODO (occlusion + snapshot):
 *  - Run ML Kit selfie-segmentation per frame; use the person mask so arms/hands
 *    render in front of the garment (subtract mask from garment alpha, like the
 *    backend's apply_occlusion).
 *  - For a true perspective warp (not just a scaled rect), draw the garment with
 *    a Skia ImageShader over a 2-triangle mesh whose vertices are quad.tl/tr/bl/br.
 *  - "Save look": capture the Skia canvas + frame and POST to /tryon/capture so
 *    it lands in the user's try-on history.
 */
