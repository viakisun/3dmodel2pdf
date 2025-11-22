import { useEffect, Suspense } from 'react';
import { Canvas, useThree } from '@react-three/fiber';
import { useGLTF, OrbitControls, PerspectiveCamera, Html, useProgress } from '@react-three/drei';
import { ErrorBoundary } from 'react-error-boundary';

interface ViewerProps {
    view: 'ISO' | 'TOP' | 'FRONT' | 'RIGHT';
    modelUrl: string;
}

function Loader() {
    const { progress } = useProgress();
    return (
        <Html center>
            <div style={{ color: 'white', fontSize: '16px' }}>
                Loading... {progress.toFixed(0)}%
            </div>
        </Html>
    );
}

function Model({ url }: { url: string }) {
    const { scene } = useGLTF(url);
    return <primitive object={scene} />;
}

function ErrorFallback({ error }: { error: Error }) {
    return (
        <Html center>
            <div style={{
                color: 'red',
                background: 'rgba(0,0,0,0.8)',
                padding: '20px',
                borderRadius: '8px',
                maxWidth: '300px'
            }}>
                <h3>Failed to load model</h3>
                <p>{error.message}</p>
            </div>
        </Html>
    );
}

function CameraController({ view }: { view: string }) {
    const { camera, controls } = useThree();

    useEffect(() => {
        if (!controls) return;

        const distance = 500;

        // Reset
        // @ts-expect-error - controls.reset() exists but not in type definitions
        controls.reset();

        switch (view) {
            case 'TOP':
                camera.position.set(0, distance, 0);
                camera.lookAt(0, 0, 0);
                break;
            case 'FRONT':
                camera.position.set(0, 0, distance);
                camera.lookAt(0, 0, 0);
                break;
            case 'RIGHT':
                camera.position.set(distance, 0, 0);
                camera.lookAt(0, 0, 0);
                break;
            case 'ISO':
            default:
                camera.position.set(distance, distance, distance);
                camera.lookAt(0, 0, 0);
                break;
        }

        camera.updateProjectionMatrix();
        // @ts-expect-error - controls.update() exists but not in type definitions
        controls.update();

    }, [view, camera, controls]);

    return null;
}

export default function Viewer({ view, modelUrl }: ViewerProps) {
    return (
        <div style={{ width: '100%', height: '100vh', background: '#1a1a1a' }}>
            <Canvas shadows dpr={[1, 2]} gl={{ preserveDrawingBuffer: true }}>
                <PerspectiveCamera makeDefault position={[100, 100, 100]} fov={50} />
                <ambientLight intensity={0.5} />
                <directionalLight position={[10, 10, 5]} intensity={1} castShadow />
                <directionalLight position={[-10, -10, -5]} intensity={0.5} />
                <ErrorBoundary fallbackRender={ErrorFallback}>
                    <Suspense fallback={<Loader />}>
                        <Model url={modelUrl} />
                    </Suspense>
                </ErrorBoundary>
                <OrbitControls makeDefault />
                <CameraController view={view} />
            </Canvas>
        </div>
    );
}
