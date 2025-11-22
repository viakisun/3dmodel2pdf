import { useLayoutEffect, useMemo } from 'react';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';

interface DualMeshModelProps {
    fillUrl: string;
    edgesUrl: string;
    edgeWidth?: number;
}

/**
 * DualMeshModel Component
 *
 * Renders a 3D model using two separate components for optimal technical drawing quality:
 * - Fill Mesh: High-quality geometry for smooth surface rendering (white fill)
 * - Edges: CAD-accurate topological edges extracted directly from STEP file (black lines)
 *
 * This approach uses pythonocc-core to extract true B-Rep edges from the STEP file,
 * eliminating ALL triangulation artifacts. No threshold needed - edges are mathematically exact!
 */
export default function DualMeshModel({
    fillUrl,
    edgesUrl,
    edgeWidth = 2.5,
}: DualMeshModelProps) {
    // Load both meshes
    const fillGLTF = useGLTF(fillUrl);
    const edgesGLTF = useGLTF(edgesUrl);

    // Clone and prepare fill mesh (smooth surfaces, white material)
    const fillScene = useMemo(() => {
        const clone = fillGLTF.scene.clone();
        clone.traverse((child) => {
            if ((child as THREE.Mesh).isMesh) {
                const mesh = child as THREE.Mesh;

                // Apply white material with polygon offset to prevent z-fighting
                mesh.material = new THREE.MeshBasicMaterial({
                    color: '#ffffff',
                    polygonOffset: true,
                    polygonOffsetFactor: 1,
                    polygonOffsetUnits: 1,
                    side: THREE.DoubleSide,
                });

                mesh.castShadow = false;
                mesh.receiveShadow = false;
            }
        });
        return clone;
    }, [fillGLTF]);

    // Clone and prepare edges (CAD-accurate topological edges)
    const edgesScene = useMemo(() => {
        const clone = edgesGLTF.scene.clone();
        clone.traverse((child) => {
            // The GLB contains LineSegments geometry directly from pythonocc
            if ((child as THREE.LineSegments).isLineSegments) {
                const lines = child as THREE.LineSegments;

                // Apply black material with specified line width
                lines.material = new THREE.LineBasicMaterial({
                    color: 0x000000,
                    linewidth: edgeWidth,
                    depthTest: true,
                    depthWrite: true,
                });
            }
        });
        return clone;
    }, [edgesGLTF, edgeWidth]);

    return (
        <group>
            <primitive object={fillScene} />
            <primitive object={edgesScene} />
        </group>
    );
}

// Preload function for better performance
DualMeshModel.preload = (fillUrl: string, edgesUrl: string) => {
    useGLTF.preload(fillUrl);
    useGLTF.preload(edgesUrl);
};
