#!/usr/bin/env python3
"""
Extract topological edges directly from STEP files using OpenCascade.

This module provides CAD-accurate edge extraction without triangulation artifacts.
It reads STEP B-Rep data and extracts true geometric edges, converting them to
line segments for 3D visualization.
"""

import sys
from pathlib import Path
from typing import List, Tuple
import numpy as np
import trimesh

from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCC.Core.GCPnts import GCPnts_UniformDeflection
from OCC.Core.TopoDS import TopoDS_Edge, topods
from OCC.Core.BRep import BRep_Tool
from OCC.Core.GeomAbs import GeomAbs_Cylinder, GeomAbs_IsoV, GeomAbs_Circle
from OCC.Core.Adaptor3d import Adaptor3d_IsoCurve
from OCC.Extend.TopologyUtils import TopologyExplorer
from OCC.Core.gp import gp_Pnt, gp_Dir, gp_Ax2


def read_step_file(step_path: str):
    """
    Read STEP file and return OpenCascade shape.

    Args:
        step_path: Path to STEP file

    Returns:
        TopoDS_Shape: OpenCascade shape object with full B-Rep data

    Raises:
        RuntimeError: If STEP file cannot be read
    """
    print(f"  → Reading STEP file: {Path(step_path).name}")

    reader = STEPControl_Reader()
    status = reader.ReadFile(step_path)

    if status != IFSelect_RetDone:
        raise RuntimeError(f"Error reading STEP file: {step_path}")

    # Transfer shapes from STEP file to OpenCascade
    reader.TransferRoots()
    shape = reader.OneShape()

    print(f"     [OK] STEP file loaded successfully")
    return shape


def extract_topological_edges(shape, filter_degenerate=True, filter_seam=True) -> Tuple[List, dict]:
    """
    Extract topological edges from an OpenCascade shape with filtering.

    Args:
        shape: TopoDS_Shape object
        filter_degenerate: Remove zero-length degenerate edges (at singularities)
        filter_seam: Remove seam edges (closure edges on cylindrical surfaces)

    Returns:
        Tuple of (edges_list, statistics_dict)
        edges_list: List of TopoDS_Edge objects
        statistics_dict: Edge statistics (total, filtered, etc.)
    """
    print(f"  → Extracting topological edges...")

    stats = {
        'total': 0,
        'degenerate': 0,
        'seam': 0,
        'valid': 0
    }

    # First pass: collect all faces for seam checking
    faces = []
    if filter_seam:
        face_explorer = TopExp_Explorer(shape, TopAbs_FACE)
        while face_explorer.More():
            faces.append(topods.Face(face_explorer.Current()))
            face_explorer.Next()

    # Second pass: extract and filter edges
    valid_edges = []
    edge_explorer = TopExp_Explorer(shape, TopAbs_EDGE)

    while edge_explorer.More():
        edge = topods.Edge(edge_explorer.Current())
        stats['total'] += 1

        # Filter degenerate edges (zero-length, at singularities like sphere poles)
        if filter_degenerate and BRep_Tool.Degenerated(edge):
            stats['degenerate'] += 1
            edge_explorer.Next()
            continue

        # Filter seam edges (closure edges on cylindrical/conical surfaces)
        is_seam = False
        if filter_seam:
            for face in faces:
                if BRep_Tool.IsClosed(edge, face):
                    is_seam = True
                    stats['seam'] += 1
                    break

        if is_seam:
            edge_explorer.Next()
            continue

        # Edge is valid
        valid_edges.append(edge)
        stats['valid'] += 1
        edge_explorer.Next()

    print(f"     [OK] Found {stats['total']} edges ({stats['valid']} valid, filtered {stats['degenerate']} degenerate, {stats['seam']} seam)")
    return valid_edges, stats


def discretize_edge(edge, deflection: float = 0.5) -> List[Tuple[float, float, float]]:
    """
    Convert a parametric edge curve into discrete 3D points.

    Args:
        edge: TopoDS_Edge object
        deflection: Maximum distance between curve and line segments (mm)
                   Lower = more points = smoother curves

    Returns:
        List of (x, y, z) tuples representing points along the edge
    """
    curve_adaptor = BRepAdaptor_Curve(edge)

    # Use GCPnts_UniformDeflection for adaptive sampling
    # This automatically adds more points where curvature is high
    discretizer = GCPnts_UniformDeflection(curve_adaptor, deflection)

    if not discretizer.IsDone():
        return []

    points = []
    for i in range(1, discretizer.NbPoints() + 1):
        pnt = discretizer.Value(i)
        points.append((pnt.X(), pnt.Y(), pnt.Z()))

    return points


def extract_cylindrical_iso_curves(shape, num_circular_sections: int = 4, deflection: float = 0.5) -> List[dict]:
    """
    Extract isoparametric curves from cylindrical surfaces.

    This generates the "cross-section outline" circles that show cylindrical
    features like motors and landing gear properly.

    Args:
        shape: TopoDS_Shape object
        num_circular_sections: Number of circular cross-sections per cylinder
        deflection: Discretization tolerance for curves

    Returns:
        List of curve dictionaries with 'type' and 'points' keys
    """
    print(f"  → Extracting cylindrical isoparametric curves...")

    iso_curves = []
    cylinder_count = 0

    # Explore all faces
    face_explorer = TopExp_Explorer(shape, TopAbs_FACE)

    while face_explorer.More():
        face = topods.Face(face_explorer.Current())

        # Get surface adaptor
        surf_adaptor = BRepAdaptor_Surface(face, True)

        # Only process cylindrical surfaces
        if surf_adaptor.GetType() != GeomAbs_Cylinder:
            face_explorer.Next()
            continue

        cylinder_count += 1

        # Get UV parameter bounds
        u_min = surf_adaptor.FirstUParameter()
        u_max = surf_adaptor.LastUParameter()
        v_min = surf_adaptor.FirstVParameter()
        v_max = surf_adaptor.LastVParameter()

        # Get cylinder properties
        try:
            gp_cyl = surf_adaptor.Cylinder()
            radius = gp_cyl.Radius()
        except:
            # Skip if cylinder properties can't be extracted
            face_explorer.Next()
            continue

        # Generate V-isoparametric curves (circles at different heights)
        # Skip if cylinder is too short
        v_range = v_max - v_min
        if v_range < 0.1:  # Less than 0.1mm tall (relaxed from 1.0mm)
            face_explorer.Next()
            continue

        # Distribute circular sections evenly along height
        v_values = np.linspace(v_min, v_max, num_circular_sections)

        for v in v_values:
            try:
                # Create iso curve at constant V (circle)
                iso_curve = Adaptor3d_IsoCurve(surf_adaptor, GeomAbs_IsoV, v)

                # Discretize the circle
                discretizer = GCPnts_UniformDeflection(iso_curve, deflection)

                if not discretizer.IsDone():
                    continue

                # Extract points
                points = []
                for i in range(1, discretizer.NbPoints() + 1):
                    pnt = discretizer.Value(i)
                    points.append((pnt.X(), pnt.Y(), pnt.Z()))

                if len(points) >= 3:  # Valid circle needs at least 3 points
                    iso_curves.append({
                        'type': 'circle',
                        'points': points,
                        'radius': radius,
                        'closed': True  # Circles should be closed
                    })
            except Exception as e:
                # Skip this iso-curve if extraction fails
                continue

        face_explorer.Next()

    print(f"     [OK] Generated {len(iso_curves)} circular iso-curves from {cylinder_count} cylinders")
    return iso_curves


def convert_iso_curves_to_line_segments(iso_curves: List[dict]) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert isoparametric curves and generator lines to line segment format.

    Args:
        iso_curves: List of curve dictionaries (can be circles or straight lines)
                   - For circles: {'type': 'circle', 'points': [...], 'closed': True}
                   - For lines: {'type': 'line', 'points': [p1, p2], 'closed': False}

    Returns:
        Tuple of (vertices, edges):
            vertices: Nx3 array of 3D points
            edges: Mx2 array of vertex indices defining line segments
    """
    if not iso_curves:
        return np.array([], dtype=np.float32).reshape(0, 3), np.array([], dtype=np.int32).reshape(0, 2)

    all_vertices = []
    all_edges = []
    vertex_count = 0

    for curve_data in iso_curves:
        points = curve_data['points']

        if len(points) < 2:
            continue

        # Add vertices
        start_idx = vertex_count
        all_vertices.extend(points)

        # Add line segments
        for i in range(len(points) - 1):
            all_edges.append([start_idx + i, start_idx + i + 1])

        # Close circles (connect last point back to first)
        if curve_data.get('closed', False) and len(points) >= 3:
            all_edges.append([start_idx + len(points) - 1, start_idx])

        vertex_count += len(points)

    vertices = np.array(all_vertices, dtype=np.float32)
    edges = np.array(all_edges, dtype=np.int32)

    return vertices, edges


def discretize_circle(circle_data: dict, deflection: float = 0.5) -> List[Tuple[float, float, float]]:
    """
    Convert a circle geometric properties to discrete 3D points.

    Args:
        circle_data: Dictionary with 'center', 'normal', 'radius' keys
        deflection: Maximum distance between curve and line segments (mm)

    Returns:
        List of (x, y, z) tuples representing points along the circle
    """
    center = gp_Pnt(circle_data['center'][0], circle_data['center'][1], circle_data['center'][2])
    normal = gp_Dir(circle_data['normal'][0], circle_data['normal'][1], circle_data['normal'][2])
    radius = circle_data['radius']

    # Create coordinate system for circle
    # Need to find a perpendicular direction to the normal
    if abs(normal.X()) < 0.9:
        x_dir = gp_Dir(1, 0, 0)
    else:
        x_dir = gp_Dir(0, 1, 0)

    # Create axis system
    ax2 = gp_Ax2(center, normal, x_dir)

    # Create circle
    from OCC.Core.gp import gp_Circ
    gp_circle = gp_Circ(ax2, radius)

    # Create edge from circle for discretization
    from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    edge_builder = BRepBuilderAPI_MakeEdge(gp_circle)

    if not edge_builder.IsDone():
        return []

    edge = edge_builder.Edge()

    # Use existing discretize_edge function
    return discretize_edge(edge, deflection)


def extract_circular_edges(shape) -> List[dict]:
    """
    Extract all circular edges from the shape and return their geometric properties.

    Args:
        shape: TopoDS_Shape object

    Returns:
        List of dictionaries with circle properties:
            - 'edge': TopoDS_Edge object
            - 'center': (x, y, z) tuple
            - 'radius': float
            - 'normal': (x, y, z) tuple (axis direction)
    """
    print(f"  → Extracting circular boundary edges...")

    circular_edges = []
    edge_explorer = TopExp_Explorer(shape, TopAbs_EDGE)

    while edge_explorer.More():
        edge = topods.Edge(edge_explorer.Current())

        # Skip degenerate edges
        if BRep_Tool.Degenerated(edge):
            edge_explorer.Next()
            continue

        # Check if edge is a circle
        curve_adaptor = BRepAdaptor_Curve(edge)

        if curve_adaptor.GetType() == GeomAbs_Circle:
            # Extract circle geometric properties
            gp_circle = curve_adaptor.Circle()
            center = gp_circle.Location()
            radius = gp_circle.Radius()
            axis = gp_circle.Axis()
            normal = axis.Direction()

            circular_edges.append({
                'edge': edge,
                'center': (center.X(), center.Y(), center.Z()),
                'radius': radius,
                'normal': (normal.X(), normal.Y(), normal.Z())
            })

        edge_explorer.Next()

    print(f"     [OK] Found {len(circular_edges)} circular edges")
    return circular_edges


def find_tube_pairs(circular_edges: List[dict], radius_tolerance: float = 0.1, angle_tolerance: float = 5.0) -> List[Tuple[dict, dict]]:
    """
    Find pairs of parallel circles with the same radius (tube end caps).

    Args:
        circular_edges: List of circular edge dictionaries from extract_circular_edges()
        radius_tolerance: Maximum radius difference (mm) to consider circles as matching
        angle_tolerance: Maximum angle difference (degrees) between normals to consider parallel

    Returns:
        List of tuples (circle1, circle2) representing tube end caps
    """
    print(f"  → Matching circular edges to find tubes...")

    tube_pairs = []
    used_indices = set()

    # Compare each circle with every other circle
    for i in range(len(circular_edges)):
        if i in used_indices:
            continue

        circle1 = circular_edges[i]

        for j in range(i + 1, len(circular_edges)):
            if j in used_indices:
                continue

            circle2 = circular_edges[j]

            # Check if radii match
            radius_diff = abs(circle1['radius'] - circle2['radius'])
            if radius_diff > radius_tolerance:
                continue

            # Check if normals are parallel (or anti-parallel)
            n1 = np.array(circle1['normal'])
            n2 = np.array(circle2['normal'])

            # Normalize
            n1 = n1 / np.linalg.norm(n1)
            n2 = n2 / np.linalg.norm(n2)

            # Calculate angle between normals
            dot_product = np.clip(np.dot(n1, n2), -1.0, 1.0)
            angle_rad = np.arccos(abs(dot_product))  # abs() to allow anti-parallel
            angle_deg = np.degrees(angle_rad)

            if angle_deg > angle_tolerance:
                continue

            # Check if circles are separated (not coincident)
            c1 = np.array(circle1['center'])
            c2 = np.array(circle2['center'])
            distance = np.linalg.norm(c2 - c1)

            # Skip if circles are too close (likely the same circle)
            if distance < 0.5:  # Less than 0.5mm apart
                continue

            # Found a matching tube pair!
            tube_pairs.append((circle1, circle2))
            used_indices.add(i)
            used_indices.add(j)
            break  # Only pair each circle once

    print(f"     [OK] Found {len(tube_pairs)} tube pairs")
    return tube_pairs


def generate_intermediate_circles(circle1: dict, circle2: dict, num_sections: int = 4) -> List[dict]:
    """
    Generate intermediate circular cross-sections along tube axis.

    Args:
        circle1: First end cap circle dictionary
        circle2: Second end cap circle dictionary
        num_sections: Total number of cross-sections (including end caps)

    Returns:
        List of circle dictionaries with 'center', 'normal', 'radius' keys
    """
    if num_sections < 2:
        return []

    c1 = np.array(circle1['center'])
    c2 = np.array(circle2['center'])
    radius = (circle1['radius'] + circle2['radius']) / 2  # Average radius

    # Use first circle's normal (they should be parallel)
    normal = circle1['normal']

    # Generate evenly spaced centers along the line between c1 and c2
    # Include endpoints (t=0 and t=1)
    t_values = np.linspace(0, 1, num_sections)

    circles = []
    for t in t_values:
        center = c1 + t * (c2 - c1)
        circles.append({
            'center': tuple(center),
            'normal': normal,
            'radius': radius,
            'closed': True
        })

    return circles


def generate_tube_generator_lines(circle1: dict, circle2: dict, num_lines: int = 4, deflection: float = 0.5) -> List[dict]:
    """
    Generate generator lines (vertical edge lines) along the cylinder surface.

    These are the straight lines running along the cylinder from one end to the other,
    which are essential for showing the cylinder's tubular structure clearly.

    Args:
        circle1: First end cap circle dictionary
        circle2: Second end cap circle dictionary
        num_lines: Number of generator lines to create around the circumference
        deflection: Used to discretize the circles to find corresponding points

    Returns:
        List of line dictionaries with 'type': 'line' and 'points' keys
    """
    # Discretize both circles to get evenly-spaced points
    points1 = discretize_circle(circle1, deflection)
    points2 = discretize_circle(circle2, deflection)

    if len(points1) < num_lines or len(points2) < num_lines:
        return []

    # Select evenly-spaced points around each circle
    # Use modulo to ensure we don't exceed the array bounds
    n1 = len(points1)
    n2 = len(points2)

    generator_lines = []

    for i in range(num_lines):
        # Calculate indices for evenly-spaced points
        idx1 = int(i * n1 / num_lines) % n1
        idx2 = int(i * n2 / num_lines) % n2

        # Create a line from point on circle1 to corresponding point on circle2
        generator_lines.append({
            'type': 'line',
            'points': [points1[idx1], points2[idx2]],
            'closed': False
        })

    return generator_lines


def edges_to_line_segments(edges: List, deflection: float = 0.5, min_length: float = 0.0) -> Tuple[np.ndarray, np.ndarray]:
    """
    Convert list of OpenCascade edges to line segment vertices and indices.

    Args:
        edges: List of TopoDS_Edge objects
        deflection: Curve discretization parameter
        min_length: Minimum TOTAL edge length to keep (0.0 = no filtering, keep all edges)

    Returns:
        Tuple of (vertices, edges):
            vertices: Nx3 array of 3D points
            edges: Mx2 array of vertex indices defining line segments
    """
    filter_msg = f"min_edge_length={min_length}mm" if min_length > 0 else "no filtering"
    print(f"  → Discretizing edges (deflection={deflection}, {filter_msg})...")

    all_vertices = []
    all_edges = []
    vertex_count = 0
    filtered_count = 0

    for edge in edges:
        points = discretize_edge(edge, deflection)

        if len(points) < 2:
            continue

        # Only filter if min_length > 0
        if min_length > 0.0:
            # Calculate TOTAL length of this entire edge
            total_length = 0.0
            for i in range(len(points) - 1):
                p1 = np.array(points[i])
                p2 = np.array(points[i + 1])
                total_length += np.linalg.norm(p2 - p1)

            # Filter entire edge if it's too short (likely artifact)
            if total_length < min_length:
                filtered_count += 1
                continue

        # Add this edge's vertices and line segments
        start_idx = vertex_count
        all_vertices.extend(points)

        for i in range(len(points) - 1):
            all_edges.append([start_idx + i, start_idx + i + 1])

        vertex_count += len(points)

    vertices = np.array(all_vertices, dtype=np.float32)
    edges = np.array(all_edges, dtype=np.int32)

    if filtered_count > 0:
        print(f"     [OK] Generated {len(vertices)} vertices, {len(edges)} line segments (filtered {filtered_count} short edges)")
    else:
        print(f"     [OK] Generated {len(vertices)} vertices, {len(edges)} line segments (all edges included)")

    return vertices, edges


def export_edges_to_glb(vertices: np.ndarray, edges: np.ndarray, output_path: str) -> bool:
    """
    Export line segments to GLB file format.

    Args:
        vertices: Nx3 array of vertex positions
        edges: Mx2 array of edge indices
        output_path: Output GLB file path

    Returns:
        True if successful, False otherwise
    """
    print(f"  → Exporting to GLB: {Path(output_path).name}")

    try:
        # Create a Path3D object (line-only geometry in trimesh)
        # trimesh.path.Path3D expects entities (line segments)
        from trimesh.path import Path3D
        from trimesh.path.entities import Line

        # Create Line entities from edges
        entities = [Line(points=[edge[0], edge[1]]) for edge in edges]

        # Create Path3D object
        path = Path3D(
            entities=entities,
            vertices=vertices
        )

        # Export to GLB using trimesh's scene export
        # GLB format requires a scene
        scene = trimesh.Scene(path)
        scene.export(output_path, file_type='glb')

        # Report file size
        size_mb = Path(output_path).stat().st_size / (1024 * 1024)
        print(f"  [OK] Success! ({size_mb:.2f} MB)")

        return True

    except Exception as e:
        print(f"  [ERROR] Export failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def extract_edges_to_glb(step_path: str, output_glb: str, deflection: float = 0.5, min_length: float = 0.0, num_circular_sections: int = 4) -> bool:
    """
    Main function: Extract edges from STEP file and export to GLB using hybrid approach.

    This combines two extraction methods:
    1. Topological edges (face boundaries) - filtered to remove degenerate/seam edges
    2. Isoparametric curves on cylindrical surfaces - generates cross-section outlines

    This hybrid approach shows both actual CAD boundaries AND cylindrical features
    (motors, landing gear pipes) properly.

    Args:
        step_path: Input STEP file path
        output_glb: Output GLB file path
        deflection: Curve approximation tolerance (0.1-2.0 recommended)
                   0.1 = very high detail, large file
                   0.5 = high detail, good balance (DEFAULT)
                   1.0 = medium detail
                   2.0 = low detail, small file
        min_length: Minimum edge length to keep (0.0 = no filtering)
        num_circular_sections: Number of circular cross-sections per cylinder (2-6 recommended)

    Returns:
        True if successful, False otherwise
    """
    try:
        # Read STEP file
        shape = read_step_file(step_path)

        # PART 1: Extract and filter topological edges
        edges, edge_stats = extract_topological_edges(shape, filter_degenerate=True, filter_seam=True)

        if not edges:
            print("  [ERROR] No valid edges found in STEP file")
            return False

        # Convert topological edges to line segments
        topo_vertices, topo_edges = edges_to_line_segments(edges, deflection, min_length)

        # Use ONLY topological edges (clean CAD data)
        print(f"  → Using topological edges only (no iso-curves)")
        combined_vertices = topo_vertices
        combined_edges = topo_edges

        if len(combined_vertices) == 0:
            print("  [ERROR] No vertices generated")
            return False

        # Export to GLB
        success = export_edges_to_glb(combined_vertices, combined_edges, output_glb)

        return success

    except Exception as e:
        print(f"  [ERROR] Edge extraction failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    """Command-line interface for testing"""

    if len(sys.argv) < 3:
        print("Usage: python extract_edges.py <input.step> <output.glb> [deflection]")
        print("\nExample:")
        print("  python extract_edges.py drone.step drone_edges.glb 0.5")
        print("\nDeflection parameter (optional, default=0.5):")
        print("  0.1 = Very high detail (large file)")
        print("  0.5 = High detail (recommended)")
        print("  1.0 = Medium detail")
        print("  2.0 = Low detail (small file)")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]
    deflection = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5

    print("=" * 60)
    print("STEP EDGE EXTRACTION")
    print("=" * 60)
    print(f"Input:      {input_file}")
    print(f"Output:     {output_file}")
    print(f"Deflection: {deflection}")
    print("=" * 60 + "\n")

    success = extract_edges_to_glb(input_file, output_file, deflection)

    if success:
        print("\n[OK] Edge extraction completed successfully!")
        sys.exit(0)
    else:
        print("\n[ERROR] Edge extraction failed")
        sys.exit(1)
