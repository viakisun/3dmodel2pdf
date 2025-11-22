import React, { useLayoutEffect, useRef, Suspense } from 'react';
import { Canvas } from '@react-three/fiber';
import { Center, Bounds, useBounds } from '@react-three/drei';
import * as THREE from 'three';
import DualMeshModel from './viewers/DualMeshModel';

interface TechnicalViewerProps {
    modelUrl: string;
    view: 'ISO' | 'TOP' | 'FRONT' | 'RIGHT' | 'ALL';
}

function Model({ url }: { url: string }) {
    // Generate edges URL by replacing .glb with _edges.glb
    const edgesUrl = url.replace('.glb', '_edges.glb');

    // No threshold parameter needed! Edges are CAD-accurate from pythonocc-core
    // All edges are true topological edges from the STEP file B-Rep data
    return <DualMeshModel fillUrl={url} edgesUrl={edgesUrl} edgeWidth={2.5} />;
}

function SceneContent({ view, modelUrl }: { view: string, modelUrl: string }) {
    const group = useRef<THREE.Group>(null);
    const bounds = useBounds();

    useLayoutEffect(() => {
        if (group.current) {
            group.current.rotation.set(0, 0, 0);

            switch (view) {
                case 'TOP':
                    group.current.rotation.x = -Math.PI / 2;
                    break;
                case 'FRONT':
                    break;
                case 'RIGHT':
                    group.current.rotation.y = -Math.PI / 2;
                    break;
                case 'ISO':
                    group.current.rotation.x = Math.PI / 5.1;
                    group.current.rotation.y = Math.PI / 4;
                    break;
            }

            bounds.refresh(group.current).clip().fit();
        }
    }, [view, bounds]);

    return (
        <group ref={group}>
            <Center>
                <Model url={modelUrl} />
            </Center>
        </group>
    );
}

function DrawingSheet({ title, viewName, scale = "NTS", children }: { title: string, viewName: string, scale?: string, children: React.ReactNode }) {
    return (
        <div style={{
            width: '100%',
            height: '100%',
            background: 'white',
            padding: '20px',
            boxSizing: 'border-box',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <div style={{
                flex: 1,
                border: '2px solid #000',
                position: 'relative',
                display: 'flex',
                flexDirection: 'column',
                overflow: 'hidden'
            }}>
                <div style={{
                    flex: 1,
                    position: 'relative',
                    overflow: 'hidden'
                }}>
                    {children}
                </div>
                <div style={{
                    height: '80px',
                    borderTop: '2px solid #000',
                    display: 'flex',
                    flexDirection: 'column',
                    background: 'white',
                    fontFamily: 'Courier New, Courier, monospace',
                    color: '#000'
                }}>
                    <div style={{ display: 'flex', borderBottom: '1px solid #000', flex: 1 }}>
                        <div style={{ padding: '4px 8px', borderRight: '1px solid #000', display: 'flex', alignItems: 'center', fontSize: '12px', fontWeight: 'bold', flex: 1 }}>
                            PROJECT: DRONE VIEWER
                        </div>
                        <div style={{ padding: '4px 8px', width: '100px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px' }}>
                            {new Date().toLocaleDateString()}
                        </div>
                    </div>
                    <div style={{ display: 'flex', borderBottom: '1px solid #000', flex: 2 }}>
                        <div style={{ padding: '4px 8px', borderRight: '1px solid #000', display: 'flex', alignItems: 'center', fontSize: '16px', fontWeight: 'bold', flex: 1, textTransform: 'uppercase' }}>
                            {title}
                        </div>
                        <div style={{ padding: '4px 8px', width: '150px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '14px', fontWeight: 'bold' }}>
                            {viewName}
                        </div>
                    </div>
                    <div style={{ display: 'flex', flex: 1 }}>
                        <div style={{ padding: '4px 8px', borderRight: '1px solid #000', display: 'flex', alignItems: 'center', fontSize: '12px', flex: 1 }}>
                            SCALE: {scale}
                        </div>
                        <div style={{ padding: '4px 8px', width: '100px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '12px' }}>
                            SHEET: 1/1
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

function SingleViewCanvas({ view, modelUrl }: { view: string, modelUrl: string }) {
    return (
        <div style={{ position: 'relative', width: '100%', height: '100%' }}>
            <Canvas
                flat
                orthographic
                gl={{
                    antialias: false,  // Disable to save resources
                    preserveDrawingBuffer: true,
                    powerPreference: 'high-performance',
                    failIfMajorPerformanceCaveat: false
                }}
                camera={{ position: [0, 0, 100], near: -10000, far: 10000, zoom: 1 }}
                style={{ width: '100%', height: '100%', background: 'white' }}
                dpr={1}  // Reduce pixel ratio to save GPU memory
            >
                <ambientLight intensity={2} />
                <Suspense fallback={null}>
                    <Bounds fit clip observe margin={1.1}>
                        <SceneContent view={view} modelUrl={modelUrl} />
                    </Bounds>
                </Suspense>
            </Canvas>
        </div>
    );
}

export default function TechnicalViewer({ view, modelUrl }: TechnicalViewerProps) {
    // Simple test first
    if (view === 'ISO') {
        return (
            <div style={{ width: '100vw', height: '100vh', background: '#f0f0f0', padding: '40px', boxSizing: 'border-box' }}>
                <DrawingSheet title="DELIVERY DRONE" viewName="ISO VIEW">
                    <SingleViewCanvas view="ISO" modelUrl={modelUrl} />
                </DrawingSheet>
            </div>
        );
    }

    if (view === 'ALL') {
        return (
            <div className="drawing-grid-container">
                <div className="grid-item">
                    <DrawingSheet title="DELIVERY DRONE" viewName="ISOMETRIC VIEW">
                        <SingleViewCanvas view="ISO" modelUrl={modelUrl} />
                    </DrawingSheet>
                </div>
                <div className="grid-item">
                    <DrawingSheet title="DELIVERY DRONE" viewName="TOP VIEW">
                        <SingleViewCanvas view="TOP" modelUrl={modelUrl} />
                    </DrawingSheet>
                </div>
                <div className="grid-item">
                    <DrawingSheet title="DELIVERY DRONE" viewName="FRONT VIEW">
                        <SingleViewCanvas view="FRONT" modelUrl={modelUrl} />
                    </DrawingSheet>
                </div>
                <div className="grid-item">
                    <DrawingSheet title="DELIVERY DRONE" viewName="RIGHT VIEW">
                        <SingleViewCanvas view="RIGHT" modelUrl={modelUrl} />
                    </DrawingSheet>
                </div>
            </div>
        );
    }

    return (
        <div className="single-view-container">
            <DrawingSheet title="DELIVERY DRONE" viewName={`${view} VIEW`}>
                <SingleViewCanvas view={view} modelUrl={modelUrl} />
            </DrawingSheet>
        </div>
    );
}
