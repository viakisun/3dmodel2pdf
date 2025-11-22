# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a STEP file viewer application for viewing drone CAD models. The project consists of:
- **Frontend**: React + TypeScript + Vite application using Three.js and React Three Fiber for 3D rendering
- **Backend**: Python script for converting STEP files to GLB format using Trimesh and Gmsh
- **3D Models**: STEP files (engineering CAD format) and their converted GLB versions

## Commands

### Frontend Development
```bash
cd frontend
npm install          # Install dependencies
npm run dev          # Start development server (http://localhost:5173)
npm run build        # Build for production (outputs to frontend/dist)
npm run lint         # Run ESLint
npm run preview      # Preview production build
```

### Backend (STEP Conversion)
```bash
cd backend
python convert_step.py <input.step> <output.glb>
```

**Example:**
```bash
python backend/convert_step.py "delivery_drone.stp" "frontend/public/delivery_drone.glb"
```

## Architecture

### Frontend Architecture

The application provides two viewing modes for 3D CAD models:

**1. 3D View Mode** (Viewer.tsx)
- Interactive 3D viewer with orbit controls
- Uses `@react-three/drei`'s `Stage` component for lighting and shadows
- PerspectiveCamera with dynamic positioning based on selected view (ISO/TOP/FRONT/RIGHT)
- Supports multiple GLB model files

**2. Technical Drawing Mode** (TechnicalViewer.tsx)
- Engineering-style orthographic projections with edge detection
- Uses OrthographicCamera for parallel projection (no perspective distortion)
- Renders models with white fill and black edges for technical documentation
- Supports single view or 4-view layout (ALL mode)
- Includes title blocks with metadata (project name, date, scale, sheet number)
- Print-optimized CSS for PDF export via browser print dialog

**View Management**
- App.tsx coordinates between the two modes and manages:
  - View selection (ISO/TOP/FRONT/RIGHT/ALL)
  - Model selection (multiple drone models)
  - Mode switching (3D vs Technical)
  - Print/export functionality

### Key Technical Details

**Camera Positioning**
- Distance from origin: 500 units for perspective, 100 for orthographic
- ISO view uses rotation: x ≈ 35.26°, y = 45°
- TOP view: camera above looking down (-90° rotation on X)
- FRONT view: camera on +Z axis
- RIGHT view: camera on +X axis (-90° rotation on Y)

**Material Handling in Technical Mode**
- Replaces all materials with MeshBasicMaterial (unlit, white)
- Uses `polygonOffset` to prevent z-fighting between faces and edges
- Edge detection threshold set to 30° for significant edges only
- Edge line width: 2.0 pixels in black

**3D Library Stack**
- `three` (v0.181): Core 3D rendering engine
- `@react-three/fiber` (v9): React renderer for Three.js
- `@react-three/drei` (v10): Helper components (Stage, OrbitControls, OrthographicCamera, Edges, Center, Bounds, View)

### Backend Architecture

**STEP to GLB Conversion Pipeline**
1. Load STEP file using Gmsh (CAD kernel)
2. Generate surface mesh with quality settings:
   - MeshSizeFromCurvature: 20 elements per 2π radians
   - MinimumCirclePoints: 12
   - MeshSizeMax: 20 units (assumes millimeters)
   - Algorithm: Frontal-Delaunay (6) for robustness
3. Export temporary STL file from Gmsh
4. Load STL into Trimesh
5. Export to GLB format (efficient binary glTF)
6. Clean up temporary files

**Dependencies**
- `trimesh`: 3D mesh processing
- `gmsh`: CAD import and meshing

## File Structure

```
├── backend/
│   ├── convert_step.py          # STEP to GLB converter script
│   └── delivery_drone.glb       # Converted model file
├── frontend/
│   ├── public/                  # Static assets (GLB models served from here)
│   ├── src/
│   │   ├── components/
│   │   │   ├── Viewer.tsx           # 3D interactive viewer component
│   │   │   └── TechnicalViewer.tsx  # Technical drawing viewer component
│   │   ├── App.tsx              # Main app with mode/view controls
│   │   ├── App.css              # Styles including print media queries
│   │   ├── main.tsx             # Entry point
│   │   └── index.css            # Global styles
│   ├── vite.config.ts           # Vite configuration
│   ├── tsconfig.json            # TypeScript project references
│   ├── tsconfig.app.json        # App TypeScript config
│   ├── tsconfig.node.json       # Node TypeScript config
│   ├── eslint.config.js         # ESLint configuration
│   └── package.json             # Dependencies and scripts
├── *.step / *.stp               # Source STEP files (CAD models)
└── CLAUDE.md                    # This file
```

## Model Files

The repository contains three drone models:
- `delivery_drone.stp` → `/model.glb`
- `Hojul drone.step` → `/hojul_drone.glb`
- `capacitor drone.step` → `/capacitor_drone.glb`

STEP files are converted to GLB and placed in `frontend/public/` for the web viewer.

## Development Notes

- The frontend uses Vite with HMR for fast development
- TypeScript strict mode is enabled
- Models are loaded on-demand via URL (no bundling)
- Technical drawing mode uses CSS `@media print` for PDF export optimization
- All Three.js type definitions come from `@types/three`
- The app expects models in the public directory at build time
