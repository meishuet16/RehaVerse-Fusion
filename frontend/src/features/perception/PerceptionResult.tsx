import type { Analysis } from '../../shared/types/contracts';

function measured(value: number | null | undefined): value is number {
  return value != null && Number.isFinite(value) && value >= 0;
}

export function PerceptionResult({ analysis }: { analysis: Analysis }) {
  const { quality, features, pause, fuzzy } = analysis;
  if (quality.status !== 'ASSESSABLE') {
    return (
      <section aria-label="Tracking quality">
        <h3>Tracking was incomplete</h3>
        <p>
          {quality.usable_count} of {quality.total_count} samples were usable.
        </p>
        <p>Keep your shoulders, elbows, wrists and hips in view for the whole recording, then try again.</p>
      </section>
    );
  }
  const range = features?.range_deficit_deg.value;
  const tilt = features?.trunk_lean_deg.value;
  const duration = pause?.status === 'MEASURED' ? pause.duration_ms : null;
  if (
    !measured(range) ||
    !measured(tilt) ||
    !measured(duration) ||
    !fuzzy?.priority ||
    !fuzzy.fired_rules.length
  ) {
    return (
      <p role="status">
        Review priority is unavailable.{' '}
        {!measured(range)
          ? 'Arm movement could not be compared with the reference.'
          : !measured(tilt)
            ? 'Check the camera calibration for trunk tilt.'
            : !measured(duration)
              ? 'Pause timing could not be measured.'
              : 'The rule analysis is incomplete.'}
      </p>
    );
  }
  return (
    <section aria-label="Movement comparison">
      <h3>Review priority · {fuzzy.priority}</h3>
      <p>
        The rules combine the estimated arm range difference, trunk tilt and longest pause to guide supervisor
        review.
      </p>
      <dl>
        <dt>Arm range shortfall against reference revision {analysis.reference_revision}</dt>
        <dd>{range.toFixed(1)}°</dd>
        <dt>Trunk tilt from calibrated vertical</dt>
        <dd>{tilt.toFixed(1)}°</dd>
        <dt>Longest pause</dt>
        <dd>{(duration / 1000).toFixed(2)} s</dd>
      </dl>
      <p>Camera angle and tracking noise can affect these estimates.</p>
      <details>
        <summary>Why this priority? View {fuzzy.fired_rules.length} active rules</summary>
        <p>Rule set {fuzzy.rule_version}</p>
        <ul>
          {fuzzy.fired_rules.map((rule) => (
            <li key={rule.rule_id}>
              <strong>{rule.rule_id}</strong> · strength {rule.strength.toFixed(3)}
              <div>
                {rule.antecedents
                  .map((term) =>
                    term
                      .replace('range_deficit_deg', 'Arm range shortfall')
                      .replace('trunk_lean_deg', 'Trunk tilt')
                      .replace('pause_duration_ms', 'Pause'),
                  )
                  .join(' · ')}
              </div>
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}
