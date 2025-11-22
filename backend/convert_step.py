"""
STEP to GLB Converter with Dual-Mesh Support

This module converts STEP CAD files to GLB format with two quality modes:
- FILL: High-quality mesh for smooth 3D rendering
- EDGES: CAD-accurate topological edges (using pythonocc-core)

Author: Claude Code
Date: 2025-11-22
"""

import sys
import os
from enum import Enum
from typing import Optional
import trimesh
import gmsh
from extract_edges import extract_edges_to_glb


class MeshQuality(Enum):
    """Mesh quality presets for different use cases"""
    FILL = "fill"           # Smooth 3D rendering (higher polygon count)
    EDGES = "edges"         # CAD-accurate edges (pythonocc topological extraction)


class MeshConfig:
    """Configuration parameters for mesh generation"""

    # Fill mesh: Optimized for smooth 3D rendering
    FILL = {
        "MeshSizeFromCurvature": 12,   # More elements for smooth curves
        "MinimumCirclePoints": 10,     # 10-sided cylinders
        "MeshSizeMax": 25,             # Medium triangle size
        "MeshSizeMin": 5,              # Fine details preserved
        "Algorithm": 6,                # Frontal-Delaunay (robust)
    }

    # Wireframe mesh: ULTRA simplification for clean technical edges
    WIREFRAME = {
        "MeshSizeFromCurvature": 1,    # Absolute minimal curve elements
        "MinimumCirclePoints": 3,      # Triangle cylinders (120° edges)
        "MeshSizeMax": 200,            # Extremely large triangles
        "MeshSizeMin": 50,             # Very coarse minimum
        "Algorithm": 1,                # MeshAdapt (simpler, faster)
    }


def _configure_mesh_quality(quality: MeshQuality) -> None:
    """
    Configure Gmsh mesh generation parameters

    Args:
        quality: MeshQuality enum (FILL or WIREFRAME)
    """
    config = MeshConfig.FILL if quality == MeshQuality.FILL else MeshConfig.WIREFRAME

    print(f"  → Configuring mesh quality: {quality.value.upper()}")
    for param, value in config.items():
        gmsh.option.setNumber(f"Mesh.{param}", value)

    # Log key parameters
    print(f"     - Circle points: {config['MinimumCirclePoints']}")
    print(f"     - Max triangle size: {config['MeshSizeMax']}")


def _generate_mesh(step_path: str) -> None:
    """
    Import STEP file and generate surface mesh

    Args:
        step_path: Path to STEP file
    """
    print(f"  → Importing STEP geometry...")
    gmsh.merge(step_path)

    print(f"  → Generating surface mesh...")
    gmsh.model.mesh.generate(2)  # 2 = surface mesh


def _export_to_glb(step_path: str, glb_path: str) -> bool:
    """
    Export mesh to GLB format via temporary STL

    Args:
        step_path: Path to STEP file (used for temp file naming)
        glb_path: Output GLB file path

    Returns:
        True if successful, False otherwise
    """
    temp_stl = step_path + ".temp.stl"

    try:
        print(f"  → Exporting to temporary STL...")
        gmsh.write(temp_stl)

        print(f"  → Loading mesh into Trimesh...")
        mesh = trimesh.load(temp_stl)

        print(f"  → Writing GLB: {os.path.basename(glb_path)}")
        mesh.export(glb_path)

        # Cleanup temp file
        if os.path.exists(temp_stl):
            os.remove(temp_stl)

        # Report file size
        size_mb = os.path.getsize(glb_path) / (1024 * 1024)
        print(f"  [OK] Success! ({size_mb:.2f} MB)")
        return True

    except Exception as e:
        print(f"  [ERROR] Export failed: {e}")
        # Cleanup on failure
        if os.path.exists(temp_stl):
            os.remove(temp_stl)
        return False


def convert_step_to_glb(
    step_path: str,
    glb_path: str,
    quality: MeshQuality = MeshQuality.FILL
) -> bool:
    """
    Convert STEP file to GLB with specified mesh quality

    Args:
        step_path: Path to input STEP file
        glb_path: Path to output GLB file
        quality: Mesh quality preset (FILL or WIREFRAME)

    Returns:
        True if conversion succeeded, False otherwise

    Example:
        >>> convert_step_to_glb("model.step", "model.glb", MeshQuality.FILL)
        >>> convert_step_to_glb("model.step", "model_wireframe.glb", MeshQuality.WIREFRAME)
    """
    print(f"\n{'='*60}")
    print(f"Converting: {os.path.basename(step_path)}")
    print(f"Quality: {quality.value.upper()}")
    print(f"{'='*60}\n")

    # Initialize Gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)  # Suppress Gmsh output

    try:
        _configure_mesh_quality(quality)
        _generate_mesh(step_path)
        success = _export_to_glb(step_path, glb_path)
        return success

    except Exception as e:
        print(f"  [ERROR] Conversion failed: {e}")
        return False

    finally:
        gmsh.finalize()


def convert_dual_meshes(step_path: str, output_base: str, deflection: float = 0.5, min_length: float = 0.0, num_circular_sections: int = 4) -> tuple[bool, bool]:
    """
    Generate both FILL mesh and EDGES (hybrid topological + isoparametric) from a single STEP file

    Args:
        step_path: Path to input STEP file
        output_base: Output path without extension (e.g., "model" → "model.glb" + "model_edges.glb")
        deflection: Curve discretization parameter for edges (0.1-2.0)
        min_length: Minimum edge length to keep (0.0 = no filtering, keep all edges)
        num_circular_sections: Number of circular cross-sections per cylinder (2-6 recommended)

    Returns:
        Tuple of (fill_success, edges_success)

    Example:
        >>> convert_dual_meshes("drone.step", "output/drone")
        Generates: output/drone.glb and output/drone_edges.glb
    """
    fill_path = f"{output_base}.glb"
    edges_path = f"{output_base}_edges.glb"

    print(f"\n{'='*60}")
    print(f"Converting: {step_path}")
    print(f"Quality: FILL + EDGES (Hybrid: Topological + Iso-curves)")
    print(f"{'='*60}\n")

    # Generate fill mesh
    fill_success = convert_step_to_glb(step_path, fill_path, MeshQuality.FILL)

    # Generate edge-only GLB using pythonocc hybrid approach
    edges_success = extract_edges_to_glb(step_path, edges_path, deflection, min_length, num_circular_sections)

    return fill_success, edges_success


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage:")
        print("  python convert_step.py <input.step> <output.glb> [quality]")
        print()
        print("Quality options:")
        print("  fill       - High-quality mesh for 3D rendering (default)")
        print("  edges      - CAD-accurate topological edges (pythonocc)")
        print("  dual       - Generate both fill and edges meshes")
        print()
        print("Examples:")
        print("  python convert_step.py model.step model.glb")
        print("  python convert_step.py model.step model.glb edges")
        print("  python convert_step.py model.step output/model dual")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]
    quality_arg = sys.argv[3] if len(sys.argv) > 3 else "fill"

    # Validate input file
    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)

    # Create output directory if needed
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Convert based on quality argument
    if quality_arg == "dual":
        # Remove .glb extension if present for dual mode
        output_base = output_file.replace(".glb", "")
        fill_ok, wire_ok = convert_dual_meshes(input_file, output_base)

        if fill_ok and wire_ok:
            print("\n[OK] Dual mesh conversion completed successfully!")
            sys.exit(0)
        else:
            print("\n[ERROR] Dual mesh conversion failed")
            sys.exit(1)
    else:
        # Single mesh conversion
        if quality_arg == "edges":
            # Use edge extraction directly
            success = extract_edges_to_glb(input_file, output_file, deflection=0.5)
            if success:
                print("\n[OK] Edge extraction completed successfully!")
                sys.exit(0)
            else:
                print("\n[ERROR] Edge extraction failed")
                sys.exit(1)
        else:
            # Fill mesh
            try:
                quality = MeshQuality(quality_arg)
            except ValueError:
                print(f"Error: Invalid quality '{quality_arg}'. Use 'fill', 'edges', or 'dual'")
                sys.exit(1)

        success = convert_step_to_glb(input_file, output_file, quality)
        sys.exit(0 if success else 1)
