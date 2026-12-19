import { expect, it } from 'vitest';
import { previewArmAngles } from '../src/features/perception/previewAngles';

it('estimates each anatomical arm from world coordinates and withholds missing angles', () => {
  const joints = [
    { id: 11, x: -1, y: 0, z: 0 },
    { id: 12, x: 1, y: 0, z: 0 },
    { id: 13, x: -1, y: 0, z: 1 },
    { id: 14, x: 1, y: 1, z: 0 },
    { id: 23, x: -1, y: 1, z: 0 },
    { id: 24, x: 1, y: 1, z: 0 },
  ].map((point) => ({ ...point, visibility: 1 }));
  expect(previewArmAngles(joints)).toEqual([90, 0]);
  expect(previewArmAngles(joints.filter(({ id }) => id !== 13))).toEqual([null, 0]);
  expect(previewArmAngles(joints.filter(({ id }) => id !== 24))).toEqual([null, null]);
});
