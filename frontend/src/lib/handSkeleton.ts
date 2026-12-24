import type { CalibrationZone, LandmarkPoint, VisualState } from '../types/protocol';

/** Standard 21-point hand skeleton topology. */
export const HAND_CONNECTIONS: ReadonlyArray<readonly [number, number]> = [
  // Thumb
  [0, 1],
  [1, 2],
  [2, 3],
  [3, 4],
  // Index
  [0, 5],
  [5, 6],
  [6, 7],
  [7, 8],
  // Middle
  [0, 9],
  [9, 10],
  [10, 11],
  [11, 12],
  // Ring
  [0, 13],
  [13, 14],
  [14, 15],
  [15, 16],
  // Pinky
  [0, 17],
  [17, 18],
  [18, 19],
  [19, 20],
  // Palm arch
  [5, 9],
  [9, 13],
  [13, 17],
];

const FINGERTIP_INDICES = new Set([4, 8, 12, 16, 20]);

export interface DrawStageOverlayOptions {
  ctx: CanvasRenderingContext2D;
  width: number;
  height: number;
  visualState: VisualState;
  calibration: CalibrationZone;
  showCalibrationZone: boolean;
  showLandmarks: boolean;
  landmarks: LandmarkPoint[];
  pointer: { x: number; y: number } | null;
  pickFirstCorner: { x: number; y: number } | null;
  accentHex: string;
}

export function drawStageOverlay({
  ctx,
  width,
  height,
  visualState,
  calibration,
  showCalibrationZone,
  showLandmarks,
  landmarks,
  pointer,
  pickFirstCorner,
  accentHex,
}: DrawStageOverlayOptions): void {
  ctx.clearRect(0, 0, width, height);

  if (showCalibrationZone) {
    const x = calibration.x_min * width;
    const y = calibration.y_min * height;
    const w = (calibration.x_max - calibration.x_min) * width;
    const h = (calibration.y_max - calibration.y_min) * height;
    const cx = x + w / 2;
    const cy = y + h / 2;

    // Subtle matte mask outside active tracking zone
    ctx.save();
    ctx.fillStyle = 'rgba(17, 18, 16, 0.36)';
    ctx.beginPath();
    ctx.rect(0, 0, width, height);
    ctx.rect(x, y, w, h);
    ctx.fill('evenodd');

    // Thin frame hairline
    const frameColor =
      visualState === 'live'
        ? 'rgba(224, 108, 88, 0.72)'
        : visualState === 'simulation'
          ? 'rgba(212, 180, 106, 0.72)'
          : visualState === 'armed'
            ? 'rgba(198, 232, 84, 0.75)'
            : 'rgba(152, 156, 146, 0.45)';

    ctx.strokeStyle = frameColor;
    ctx.lineWidth = 1;
    ctx.strokeRect(Math.round(x) + 0.5, Math.round(y) + 0.5, Math.round(w), Math.round(h));

    // Precision corner ticks
    const tick = Math.min(18, Math.max(10, Math.min(w, h) * 0.09));
    ctx.strokeStyle = accentHex;
    ctx.lineWidth = 2;
    ctx.beginPath();
    // Top-left
    ctx.moveTo(x, y + tick);
    ctx.lineTo(x, y);
    ctx.lineTo(x + tick, y);
    // Top-right
    ctx.moveTo(x + w - tick, y);
    ctx.lineTo(x + w, y);
    ctx.lineTo(x + w, y + tick);
    // Bottom-right
    ctx.moveTo(x + w, y + h - tick);
    ctx.lineTo(x + w, y + h);
    ctx.lineTo(x + w - tick, y + h);
    // Bottom-left
    ctx.moveTo(x + tick, y + h);
    ctx.lineTo(x, y + h);
    ctx.lineTo(x, y + h - tick);
    ctx.stroke();

    // Subtle center crosshair
    ctx.strokeStyle = 'rgba(234, 235, 230, 0.16)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx - 8, cy);
    ctx.lineTo(cx + 8, cy);
    ctx.moveTo(cx, cy - 8);
    ctx.lineTo(cx, cy + 8);
    ctx.stroke();
    ctx.restore();
  }

  // First corner pin during 2-corner interactive calibration
  if (pickFirstCorner) {
    const px = pickFirstCorner.x * width;
    const py = pickFirstCorner.y * height;
    ctx.save();
    ctx.strokeStyle = '#C6E854';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(px, py, 7, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = '#C6E854';
    ctx.beginPath();
    ctx.arc(px, py, 2.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Hand landmark skeleton
  if (showLandmarks && landmarks.length === 21) {
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.strokeStyle =
      visualState === 'live'
        ? 'rgba(224, 108, 88, 0.85)'
        : visualState === 'simulation'
          ? 'rgba(212, 180, 106, 0.9)'
          : 'rgba(198, 232, 84, 0.88)';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    for (const [a, b] of HAND_CONNECTIONS) {
      const pa = landmarks[a];
      const pb = landmarks[b];
      if (!pa || !pb) continue;
      ctx.moveTo(pa.x * width, pa.y * height);
      ctx.lineTo(pb.x * width, pb.y * height);
    }
    ctx.stroke();

    for (let i = 0; i < landmarks.length; i += 1) {
      const pt = landmarks[i];
      if (!pt) continue;
      const isTip = FINGERTIP_INDICES.has(i);
      const radius = isTip ? 3.8 : 2.3;
      ctx.beginPath();
      ctx.arc(pt.x * width, pt.y * height, radius, 0, Math.PI * 2);
      ctx.fillStyle = isTip ? '#EAEBE6' : accentHex;
      ctx.fill();
      if (isTip) {
        ctx.strokeStyle = '#111210';
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  // Precision pointer reticle when actively pointing
  if (pointer) {
    const px = Math.max(0, Math.min(1, pointer.x)) * width;
    const py = Math.max(0, Math.min(1, pointer.y)) * height;
    ctx.save();

    // Soft halo
    const glow = ctx.createRadialGradient(px, py, 2, px, py, 22);
    glow.addColorStop(0, `${accentHex}66`);
    glow.addColorStop(1, `${accentHex}00`);
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(px, py, 22, 0, Math.PI * 2);
    ctx.fill();

    // Outer reticle ring
    ctx.strokeStyle = accentHex;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(px, py, 9, 0, Math.PI * 2);
    ctx.stroke();

    // Crosshair ticks
    ctx.beginPath();
    ctx.moveTo(px - 14, py);
    ctx.lineTo(px - 6, py);
    ctx.moveTo(px + 6, py);
    ctx.lineTo(px + 14, py);
    ctx.moveTo(px, py - 14);
    ctx.lineTo(px, py - 6);
    ctx.moveTo(px, py + 6);
    ctx.lineTo(px, py + 14);
    ctx.stroke();

    // Center dot
    ctx.fillStyle = '#EAEBE6';
    ctx.beginPath();
    ctx.arc(px, py, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
}
