import { createRoot } from 'react-dom/client';
import { Poc } from './Poc';
import '../../src/shared/styles/base.css';
import '../../src/features/replay/MotionMirrorPage.css';

const root = document.getElementById('root');
if (!root) throw new Error('PoC root missing');
createRoot(root).render(<Poc />);
