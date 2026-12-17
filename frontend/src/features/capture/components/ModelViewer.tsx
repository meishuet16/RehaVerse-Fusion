import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

interface ModelViewerProps {
  src: string;
  /** Initial turn of the model around the vertical axis, in radians. */
  yaw?: number;
  onError: () => void;
}

function disposeModel(root: THREE.Object3D) {
  root.traverse((node) => {
    if (!(node instanceof THREE.Mesh)) return;
    node.geometry.dispose();
    for (const material of [node.material].flat() as THREE.Material[]) {
      for (const value of Object.values(material)) {
        if (value instanceof THREE.Texture) value.dispose();
      }
      material.dispose();
    }
  });
}

/** GLB preview that orbits slowly by itself and can be dragged. Stays still if the user prefers reduced motion. */
export default function ModelViewer({ src, yaw = 0, onError }: ModelViewerProps) {
  const hostRef = useRef<HTMLSpanElement>(null);
  const onErrorRef = useRef(onError);
  useEffect(() => {
    onErrorRef.current = onError;
  }, [onError]);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      onErrorRef.current();
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment();
    const environment = pmrem.fromScene(room, 0.04);
    scene.environment = environment.texture;
    room.dispose();
    pmrem.dispose();

    const camera = new THREE.PerspectiveCamera(30, 1, 0.01, 20);
    camera.position.set(0, 0, 2.15);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enablePan = false;
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 1.3;
    controls.maxDistance = 3.2;
    controls.autoRotateSpeed = 2;

    // Auto-rotate pauses while the user orbits or zooms, and resumes after a short idle.
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let interacting = false;
    let idleTimer: number | undefined;
    const syncAutoRotate = () => {
      controls.autoRotate = !interacting && idleTimer === undefined && !reducedMotion.matches;
    };
    const onInteractionStart = () => {
      interacting = true;
      window.clearTimeout(idleTimer);
      idleTimer = undefined;
      syncAutoRotate();
    };
    const onInteractionEnd = () => {
      interacting = false;
      window.clearTimeout(idleTimer);
      idleTimer = window.setTimeout(() => {
        idleTimer = undefined;
        syncAutoRotate();
      }, 2000);
      syncAutoRotate();
    };
    controls.addEventListener('start', onInteractionStart);
    controls.addEventListener('end', onInteractionEnd);
    reducedMotion.addEventListener('change', syncAutoRotate);
    syncAutoRotate();

    const render = () => renderer.render(scene, camera);
    controls.addEventListener('change', render);

    const resize = () => {
      const { clientWidth: width, clientHeight: height } = host;
      if (!width || !height) return;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      render();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(host);

    let disposed = false;
    let model: THREE.Object3D | null = null;

    // The loop runs only while the model is loaded, on screen and in a visible tab.
    let onScreen = true;
    let last = 0;
    const tick = (now: number) => {
      controls.update(Math.min(now - last, 100) / 1000);
      last = now;
    };
    const syncLoop = () => {
      const running = !disposed && model !== null && onScreen && !document.hidden;
      last = performance.now();
      renderer.setAnimationLoop(running ? tick : null);
    };
    const visibility = new IntersectionObserver((entries) => {
      onScreen = entries.at(-1)?.isIntersecting ?? true;
      syncLoop();
    });
    visibility.observe(host);
    document.addEventListener('visibilitychange', syncLoop);
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).load(
      src,
      (gltf) => {
        if (disposed) {
          disposeModel(gltf.scene);
          return;
        }
        model = gltf.scene;
        model.position.sub(new THREE.Box3().setFromObject(model).getCenter(new THREE.Vector3()));
        const turntable = new THREE.Group();
        turntable.rotation.y = yaw;
        turntable.add(model);
        scene.add(turntable);
        host.dataset.state = 'ready';
        resize();
        syncLoop();
      },
      undefined,
      () => {
        if (!disposed) onErrorRef.current();
      },
    );

    return () => {
      disposed = true;
      renderer.setAnimationLoop(null);
      observer.disconnect();
      visibility.disconnect();
      document.removeEventListener('visibilitychange', syncLoop);
      reducedMotion.removeEventListener('change', syncAutoRotate);
      window.clearTimeout(idleTimer);
      controls.dispose();
      if (model) disposeModel(model);
      environment.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    };
  }, [src, yaw]);

  return <span ref={hostRef} className="rv-xcard__viewer" aria-hidden="true" />;
}
