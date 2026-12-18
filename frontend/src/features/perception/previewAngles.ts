import type { Landmark } from '../../shared/types/contracts';

type Vector = readonly [number, number, number];

function angleDegrees(arm: Vector, torso: Vector): number | null {
  const armLength = Math.hypot(...arm);
  const torsoLength = Math.hypot(...torso);
  if (!Number.isFinite(armLength) || !Number.isFinite(torsoLength)) return null;
  if (armLength <= 1e-12 || torsoLength <= 1e-12) return null;
  const cosine = arm.reduce(
    (sum, value, index) => sum + (value / armLength) * (torso[index] / torsoLength),
    0,
  );
  return Math.round((Math.acos(Math.max(-1, Math.min(1, cosine))) * 180) / Math.PI);
}

/** Upper-arm angle from torso-down, using the same geometry as the backend. */
export function previewArmAngles(landmarks: readonly Landmark[]): readonly [number | null, number | null] {
  const points = new Map(landmarks.map((point) => [point.id, point]));
  const leftShoulder = points.get(11);
  const rightShoulder = points.get(12);
  const leftHip = points.get(23);
  const rightHip = points.get(24);
  if (!leftShoulder || !rightShoulder || !leftHip || !rightHip) return [null, null];

  const down = (axis: 'x' | 'y' | 'z') =>
    (leftHip[axis] + rightHip[axis]) / 2 - (leftShoulder[axis] + rightShoulder[axis]) / 2;
  const torsoDown: Vector = [down('x'), down('y'), down('z')];
  const armAngle = (shoulder: Landmark, elbowId: number) => {
    const elbow = points.get(elbowId);
    if (!elbow) return null;
    return angleDegrees([elbow.x - shoulder.x, elbow.y - shoulder.y, elbow.z - shoulder.z], torsoDown);
  };
  return [armAngle(leftShoulder, 13), armAngle(rightShoulder, 14)];
}
