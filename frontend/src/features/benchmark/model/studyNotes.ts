import type { TaskId } from './studies';

/** Known, protocol-level limitations: true before and after any result. */
export const STUDY_LIMITATIONS: Record<TaskId, string[]> = {
  KIMORE_CTS_REGRESSION: [
    'The total score is a label annotated in the KIMORE dataset. It is used here only as a research target, not as an assessment of anyone.',
    'Small samples can produce wide intervals. Check fold variation before interpreting a difference.',
    'Recordings come from a Kinect depth sensor; nothing here is evidence about webcam sessions in RehaVerse.',
  ],
  UIPRMD_M07_BINARY: [
    'The source study reports ten healthy participants. Eligible subject counts still depend on data quality.',
    '“Suboptimal” repetitions were performed deliberately by healthy participants; they do not describe patients or injury.',
    'Labels say only correct or suboptimal; they carry no error type or severity.',
  ],
};

export const GENERAL_LIMITATIONS = [
  'Offline benchmark on public research data. Not validated for clinical use.',
  'Results are never used as feedback on a RehaVerse session.',
];

export const METHOD_NOTES = [
  {
    term: 'v0.2 protocol',
    text: 'Seed 3103 fixes subject assignment. The training fold supplies the mean or majority. Ridge uses inner validation MAE. Logistic regression uses C = 1. Both fit scaling on training data only.',
  },
  {
    term: 'Scratch CNN',
    text: '128 time steps feed two convolutions with 32 and 64 filters. Max pooling follows the first block. Global averaging feeds one score or binary logit. The planned CPU run uses Adam, explicit L2 and a 100-epoch limit with patience 10.',
  },
  {
    term: 'Reproduction',
    text: 'See docs/experiments/p2/REPRODUCTION.md. Run-specific resources and learning curves require verified training logs and are unavailable in this view.',
  },
  {
    term: 'Separate studies',
    text: 'The crisp and fuzzy comparison awaits raw m07 evidence. Watch fusion and live classification are disabled pending clearance and feasibility checks.',
  },
  {
    term: 'Held-out evaluation',
    text: 'Each subject is tested by a model trained without any of that subject’s recordings, using five folds fixed before any result.',
  },
  {
    term: 'Baselines',
    text: 'Every comparison includes a baseline that ignores the movement data (training-fold mean or majority class).',
  },
  {
    term: '95% intervals',
    text: 'Subject-cluster bootstrap over the fixed held-out predictions. They reflect which subjects were sampled, not retraining variability.',
  },
  {
    term: 'What is compared',
    text: 'Only runs with the same dataset version and split. A model with several runs in a group is listed but not plotted, so no result is picked after the fact.',
  },
  {
    term: 'Privacy',
    text: 'Only aggregate results are shown. No individual recordings, subjects or predictions appear in the Research Lab.',
  },
];
