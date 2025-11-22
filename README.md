# 3D Model to PDF Technical Drawing Viewer

A professional web-based viewer for converting STEP CAD files into technical drawings with PDF export capability. View drone 3D models with CAD-accurate edge extraction and orthographic projections suitable for engineering documentation.

## Features

- **CAD-Accurate Edge Extraction**: Uses pythonocc-core for true B-Rep topological edge extraction from STEP files
- **Dual-Mesh System**: Separate high-quality fill mesh and precise edge geometry
- **Multiple View Modes**:
  - 3D Interactive View with orbit controls
  - Technical Drawing Mode with orthographic projections (ISO, TOP, FRONT, RIGHT, ALL)
- **Professional Drawing Sheets**: Engineering-style title blocks with metadata
- **PDF Export**: Print-optimized CSS for direct browser PDF export
- **Multiple Models**: Support for various drone designs

## Tech Stack

### Frontend
- **React** + **TypeScript** + **Vite**: Modern development stack
- **Three.js** + **React Three Fiber**: 3D rendering engine
- **@react-three/drei**: Helper components for Three.js

### Backend
- **Python 3.x**: STEP file processing
- **pythonocc-core**: CAD kernel for B-Rep topology extraction
- **Gmsh**: Mesh generation for fill geometry
- **Trimesh**: Mesh processing and GLB export

## Installation

### Prerequisites
- Node.js 18+ and npm
- Python 3.8+
- Conda (recommended for pythonocc-core)

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:5173`

### Backend Setup

1. Create conda environment (recommended):
```bash
conda create -n cad-viewer python=3.11
conda activate cad-viewer
```

2. Install pythonocc-core:
```bash
conda install -c conda-forge pythonocc-core
```

3. Install other dependencies:
```bash
cd backend
pip install -r requirements.txt
```

## Usage

### Converting STEP Files to GLB

Convert all models in batch:
```bash
cd backend
python convert_all_dual.py
```

Convert a single model:
```bash
python convert_step.py ../models/drone.step ../frontend/public/drone.glb dual
```

This generates:
- `drone.glb`: High-quality fill mesh for surface rendering
- `drone_edges.glb`: CAD-accurate edges from B-Rep topology

### Viewing Models

1. Start the frontend dev server:
```bash
cd frontend
npm run dev
```

2. Open `http://localhost:5173` in your browser

3. Use the view selector to switch between:
   - **3D View**: Interactive orbit controls
   - **Technical Drawings**: ISO/TOP/FRONT/RIGHT/ALL orthographic views

### Exporting to PDF

1. Switch to Technical Drawing mode
2. Select desired view (or ALL for 4-view layout)
3. Use browser Print function (Ctrl+P / Cmd+P)
4. Save as PDF

## Project Structure

```
3dmodel2pdf/
├── frontend/                   # React frontend application
│   ├── src/
│   │   ├── components/
│   │   │   ├── Viewer.tsx              # 3D interactive viewer
│   │   │   ├── TechnicalViewer.tsx     # Technical drawing viewer
│   │   │   └── viewers/
│   │   │       └── DualMeshModel.tsx   # Dual-mesh rendering component
│   │   ├── App.tsx             # Main application
│   │   └── main.tsx            # Entry point
│   ├── public/                 # Static assets & GLB models
│   └── package.json
│
├── backend/                    # Python STEP conversion tools
│   ├── convert_step.py         # Single file converter
│   ├── extract_edges.py        # B-Rep edge extraction module
│   ├── convert_all_dual.py     # Batch converter
│   └── requirements.txt        # Python dependencies
│
├── models/                     # Source STEP files
│   ├── delivery_drone.stp
│   ├── Hojul drone.step
│   └── capacitor drone.step
│
└── README.md
```

## How It Works

### Edge Extraction Pipeline

1. **B-Rep Topology Extraction**:
   - Reads STEP file using pythonocc-core
   - Extracts topological edges from boundary representation
   - Filters degenerate and seam edges

2. **Edge Discretization**:
   - Converts parametric curves to line segments
   - Uses GCPnts_UniformDeflection for adaptive sampling
   - Preserves CAD accuracy (deflection = 0.5mm)

3. **GLB Export**:
   - Exports line segments as Path3D geometry
   - Creates separate GLB file for edges
   - Lightweight format (~0.5 MB per model)

### Dual-Mesh Rendering

The viewer uses two separate meshes for optimal quality:

- **Fill Mesh**: Smooth surface geometry from Gmsh
  - 10-sided cylinder approximation
  - Medium triangle size for performance
  - White MeshBasicMaterial with polygon offset

- **Edge Mesh**: CAD-accurate topological edges
  - True B-Rep edges (no triangulation artifacts)
  - Black LineBasicMaterial (2.5px width)
  - Mathematically exact representation

## Technical Drawing Features

- **Orthographic Projection**: Parallel projection (no perspective distortion)
- **Standard Views**:
  - ISO: Isometric (35.26° X, 45° Y rotation)
  - TOP: Plan view from above
  - FRONT: Front elevation
  - RIGHT: Right side elevation
- **Title Blocks**: Project name, date, scale, sheet number
- **Print Optimization**: CSS `@media print` rules for PDF export

## Configuration

### Mesh Quality (backend/convert_step.py)

```python
FILL = {
    "MeshSizeFromCurvature": 12,   # Curve smoothness
    "MinimumCirclePoints": 10,     # Cylinder sides
    "MeshSizeMax": 25,             # Triangle size
    "Algorithm": 6,                # Frontal-Delaunay
}
```

### Edge Parameters

```python
deflection = 0.5      # Curve discretization (mm)
min_length = 0.0      # Minimum edge length filter
```

## Building for Production

```bash
cd frontend
npm run build
```

Output will be in `frontend/dist/`. Deploy to any static hosting service.

## License

MIT

## Author

Created with Claude Code

## Contributing

Contributions welcome! Please open an issue or submit a pull request.
