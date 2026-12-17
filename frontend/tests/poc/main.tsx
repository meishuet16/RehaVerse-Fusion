import { createRoot } from 'react-dom/client';
import { Poc } from './Poc';
import { ReviewPoc } from './ReviewPoc';
import '../../src/shared/styles/base.css';
import '../../src/features/replay/MotionMirrorPage.css';

const root = document.getElementById('root');
if (!root) throw new Error('PoC root missing');
createRoot(root).render(
  new URLSearchParams(location.search).get('poc') === 'review' ? <ReviewPoc /> : <Poc />,
);
