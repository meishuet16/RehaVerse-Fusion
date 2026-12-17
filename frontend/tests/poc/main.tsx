import { createRoot } from 'react-dom/client';
import { Poc } from './Poc';
import { ReviewPoc } from './ReviewPoc';
import { ReviewIntegrationPoc } from './ReviewIntegrationPoc';
import { installReviewStoryResponses } from './reviewStoryResponses';
import '../../src/shared/styles/base.css';
import '../../src/features/replay/MotionMirrorPage.css';

const root = document.getElementById('root');
if (!root) throw new Error('PoC root missing');
const story = new URLSearchParams(location.search).get('poc');
if (story === 'review-integration') installReviewStoryResponses();
createRoot(root).render(
  story === 'review-integration' ? <ReviewIntegrationPoc /> : story === 'review' ? <ReviewPoc /> : <Poc />,
);
