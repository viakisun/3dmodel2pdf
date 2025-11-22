#!/usr/bin/env python3
"""
Analyze edge angles in wireframe GLB mesh
"""
import trimesh
import numpy as np
from pathlib import Path

def analyze_edge_angles(glb_path):
    """Analyze the distribution of edge angles in a mesh"""

    # Load mesh
    print(f"Loading: {glb_path}")
    scene = trimesh.load(glb_path)

    # Get geometry (handle both single mesh and scene)
    if isinstance(scene, trimesh.Scene):
        meshes = list(scene.geometry.values())
        if not meshes:
            print("No geometry found in scene")
            return
        mesh = meshes[0]  # Use first mesh
    else:
        mesh = scene

    print(f"Vertices: {len(mesh.vertices)}")
    print(f"Faces: {len(mesh.faces)}")

    # Use trimesh's built-in edge detection
    edges = mesh.edges_unique
    face_adjacency = mesh.face_adjacency
    face_adjacency_angles = mesh.face_adjacency_angles

    # Convert to degrees
    angles_deg = np.degrees(face_adjacency_angles)

    print(f"\n=== EDGE ANGLE ANALYSIS ===")
    print(f"Total unique edges: {len(edges)}")
    print(f"Adjacent face pairs: {len(angles_deg)}")
    print(f"\nAngle Statistics:")
    print(f"  Min:    {angles_deg.min():.1f}°")
    print(f"  Max:    {angles_deg.max():.1f}°")
    print(f"  Mean:   {angles_deg.mean():.1f}°")
    print(f"  Median: {np.median(angles_deg):.1f}°")

    print(f"\nAngle Distribution:")
    bins = [0, 5, 10, 20, 30, 40, 45, 50, 60, 70, 80, 90, 180]
    for i in range(len(bins)-1):
        count = np.sum((angles_deg >= bins[i]) & (angles_deg < bins[i+1]))
        pct = count / len(angles_deg) * 100
        print(f"  {bins[i]:3d}° - {bins[i+1]:3d}°: {count:5d} edges ({pct:5.1f}%)")

    print(f"\nThreshold Analysis (what % of edges would be visible):")
    for threshold in [20, 25, 30, 35, 40, 45, 50, 60, 70]:
        visible = np.sum(angles_deg >= threshold)
        pct = visible / len(angles_deg) * 100
        print(f"  Threshold {threshold:2d}°: {visible:5d} edges visible ({pct:5.1f}%)")

if __name__ == "__main__":
    glb_path = Path("frontend/public/delivery_drone_wireframe.glb")
    analyze_edge_angles(glb_path)
