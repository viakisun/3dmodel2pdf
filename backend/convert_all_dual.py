#!/usr/bin/env python3
"""
Batch Dual-Mesh Converter for All Drone Models

Converts all STEP files in the project to dual GLB meshes:
- High-quality FILL mesh for 3D rendering
- CAD-accurate EDGES (topological extraction via pythonocc-core)

Author: Claude Code
Date: 2025-11-22
"""

import os
import time
from pathlib import Path
from convert_step import convert_dual_meshes


# Model definitions: (source_file, output_base_name)
MODELS = [
    ("../models/delivery_drone.stp", "delivery_drone"),
    ("../models/Hojul drone.step", "hojul_drone"),
    ("../models/capacitor drone.step", "capacitor_drone"),
]

# Output directory
OUTPUT_DIR = Path("../frontend/public")


def print_header():
    """Print stylized header"""
    print("\n" + "=" * 70)
    print(" " * 15 + "DUAL-MESH BATCH CONVERTER")
    print("=" * 70 + "\n")


def print_summary(results: list[tuple[str, bool, bool, float]]):
    """
    Print conversion summary

    Args:
        results: List of (model_name, fill_success, edges_success, time_seconds)
    """
    print("\n" + "=" * 70)
    print("CONVERSION SUMMARY")
    print("=" * 70 + "\n")

    total_time = sum(r[3] for r in results)
    successes = sum(1 for r in results if r[1] and r[2])
    failures = len(results) - successes

    for model_name, fill_ok, edges_ok, duration in results:
        status = "[OK]" if (fill_ok and edges_ok) else "[FAIL]"
        print(f"{status} {model_name:<25} ({duration:.1f}s)")

        if not fill_ok:
            print(f"    [ERROR] Fill mesh failed")
        if not edges_ok:
            print(f"    [ERROR] Edges extraction failed")

    print()
    print(f"Total: {len(results)} models")
    print(f"Success: {successes}")
    print(f"Failed: {failures}")
    print(f"Total time: {total_time:.1f}s")
    print("\n" + "=" * 70 + "\n")


def get_file_sizes(output_base: Path) -> tuple[float, float]:
    """
    Get file sizes in MB

    Args:
        output_base: Base path without extension

    Returns:
        Tuple of (fill_size_mb, edges_size_mb)
    """
    fill_path = output_base.with_suffix(".glb")
    edges_path = output_base.with_name(output_base.stem + "_edges.glb")

    fill_size = fill_path.stat().st_size / (1024 * 1024) if fill_path.exists() else 0
    edges_size = edges_path.stat().st_size / (1024 * 1024) if edges_path.exists() else 0

    return fill_size, edges_size


def main():
    """Main conversion workflow"""
    print_header()

    # Ensure output directory exists
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    for idx, (step_file, output_name) in enumerate(MODELS, 1):
        print(f"\n[{idx}/{len(MODELS)}] Processing: {step_file}")
        print("-" * 70)

        # Check if source file exists
        step_path = Path(step_file)
        if not step_path.exists():
            # Try looking in parent directory
            step_path = Path("..") / step_file
            if not step_path.exists():
                print(f"  [ERROR] Source file not found: {step_file}")
                results.append((output_name, False, False, 0.0))
                continue

        # Convert
        output_base = OUTPUT_DIR / output_name
        start_time = time.time()

        try:
            fill_ok, edges_ok = convert_dual_meshes(
                str(step_path),
                str(output_base),
                deflection=0.5,
                min_length=0.0,
                num_circular_sections=4  # 4 cross-section circles per cylinder for clear visualization
            )
            duration = time.time() - start_time

            # Report file sizes
            if fill_ok and edges_ok:
                fill_size, edges_size = get_file_sizes(output_base)
                print(f"\n  File sizes:")
                print(f"    - Fill mesh:  {fill_size:.2f} MB")
                print(f"    - Edges mesh: {edges_size:.2f} MB")
                print(f"    - Total:      {fill_size + edges_size:.2f} MB")

            results.append((output_name, fill_ok, edges_ok, duration))

        except Exception as e:
            duration = time.time() - start_time
            print(f"  [ERROR] Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            results.append((output_name, False, False, duration))

    # Print summary
    print_summary(results)

    # Exit with error code if any conversions failed
    all_success = all(fill_ok and edges_ok for _, fill_ok, edges_ok, _ in results)
    exit(0 if all_success else 1)


if __name__ == "__main__":
    main()
