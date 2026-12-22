import type { CameraMetadata } from '../../../shared/types/contracts';
import { PERCEPTION_COORDINATE_VERSION } from '../../perception';
import type { SequenceVersions } from './attemptSequence';

/** What the approved reference was captured with. The attempt has to match it exactly. */
export type ReferenceProfile = SequenceVersions;

export type ProfileProblem =
  | 'MISSING_CAMERA_METADATA'
  | 'MISSING_PIPELINE_VERSION'
  | 'MISSING_FRAMING_PROFILE'
  | 'INCOMPATIBLE_PIPELINE_VERSION'
  | 'INCOMPATIBLE_FRAMING_PROFILE'
  | 'INCOMPATIBLE_COORDINATE_VERSION';

export type ProfileCheck =
  { ok: true; versions: SequenceVersions } | { ok: false; problems: ProfileProblem[] };

/**
 * Compares what the live camera actually reports with the approved reference profile.
 *
 * The attempt's versions come only from the camera: the pipeline the adapter really runs, the
 * framing profile the stage was configured with, and the coordinate convention it stores. They are
 * never copied from the reference, so an incompatible attempt is refused here instead of being
 * relabelled to pass the server's check.
 */
export function checkCaptureProfile(
  camera: CameraMetadata | null,
  reference: ReferenceProfile | null,
  coordinateVersion: string = PERCEPTION_COORDINATE_VERSION,
): ProfileCheck {
  if (camera === null) return { ok: false, problems: ['MISSING_CAMERA_METADATA'] };
  const pipeline = camera.pipeline_version;
  const framing = camera.framing_protocol_revision;
  const problems: ProfileProblem[] = [];
  if (!pipeline) problems.push('MISSING_PIPELINE_VERSION');
  if (!framing) problems.push('MISSING_FRAMING_PROFILE');
  if (problems.length > 0 || reference === null || !pipeline || !framing) {
    return { ok: false, problems: problems.length > 0 ? problems : ['MISSING_CAMERA_METADATA'] };
  }
  if (pipeline !== reference.pipeline_version) problems.push('INCOMPATIBLE_PIPELINE_VERSION');
  if (framing !== reference.framing_revision) problems.push('INCOMPATIBLE_FRAMING_PROFILE');
  if (coordinateVersion !== reference.coordinate_version) problems.push('INCOMPATIBLE_COORDINATE_VERSION');
  if (problems.length > 0) return { ok: false, problems };
  return {
    ok: true,
    versions: {
      pipeline_version: pipeline,
      framing_revision: framing,
      coordinate_version: coordinateVersion,
    },
  };
}

const MESSAGES: Record<ProfileProblem, string> = {
  MISSING_CAMERA_METADATA: 'The camera has not reported how it is set up yet.',
  MISSING_PIPELINE_VERSION: 'The camera did not report which pose model it uses.',
  MISSING_FRAMING_PROFILE: 'The camera is not using an approved framing profile.',
  INCOMPATIBLE_PIPELINE_VERSION:
    'This reference was recorded with a different pose model than this camera uses.',
  INCOMPATIBLE_FRAMING_PROFILE:
    'This reference was recorded with a different framing profile than this camera uses.',
  INCOMPATIBLE_COORDINATE_VERSION:
    'This reference stores coordinates in a different convention than this camera produces.',
};

export function describeProfileProblems(problems: readonly ProfileProblem[]): string {
  return problems.map((problem) => MESSAGES[problem]).join(' ');
}
