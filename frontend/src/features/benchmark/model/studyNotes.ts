import type { TaskId } from './studies';

/** Known, protocol-level limitations: true before and after any result. */
export const STUDY_LIMITATIONS: Record<TaskId, string[]> = {
  KIMORE_CTS_REGRESSION: [
    'The total score is a label annotated in the KIMORE dataset. It is used here only as a research target, not as an assessment of anyone.',
    'Subject numbers are small, so intervals are wide and a single fold can shift the result.',
    'Recordings come from a Kinect depth sensor; nothing here is evidence about webcam sessions in RehaVerse.',
  ],
  UIPRMD_M07_BINARY: [
    'UI-PRMD has ten healthy participants, so every test fold holds only two people.',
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
