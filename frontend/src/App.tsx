import { useState } from 'react';
import './App.css';
import Viewer from './components/Viewer';
import TechnicalViewer from './components/TechnicalViewer';

type ViewType = 'ISO' | 'TOP' | 'FRONT' | 'RIGHT' | 'ALL';

const MODELS = [
  { name: 'Delivery Drone', url: '/delivery_drone.glb' },
  { name: 'Hojul Drone', url: '/hojul_drone.glb' },
  { name: 'Capacitor Drone', url: '/capacitor_drone.glb' },
];

function App() {
  const [view, setView] = useState<ViewType>('ISO');
  const [currentModel, setCurrentModel] = useState(MODELS[0].url);
  const [isTechnicalMode, setIsTechnicalMode] = useState(false);

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="App">
      <div className="controls no-print">
        <h1>STEP Viewer {isTechnicalMode ? '(Technical)' : ''}</h1>

        <div className="control-section">
          <label>Mode</label>
          <div className="button-group">
            <button
              className={!isTechnicalMode ? 'active' : ''}
              onClick={() => setIsTechnicalMode(false)}
            >
              3D View
            </button>
            <button
              className={isTechnicalMode ? 'active' : ''}
              onClick={() => setIsTechnicalMode(true)}
            >
              Technical Drawing
            </button>
          </div>
        </div>

        <div className="control-section">
          <label>Model</label>
          <select
            value={currentModel}
            onChange={(e) => setCurrentModel(e.target.value)}
          >
            {MODELS.map(model => (
              <option key={model.url} value={model.url}>
                {model.name}
              </option>
            ))}
          </select>
        </div>

        <div className="control-section">
          <label>View</label>
          <div className="button-group">
            <button className={view === 'ISO' ? 'active' : ''} onClick={() => setView('ISO')}>ISO</button>
            <button className={view === 'TOP' ? 'active' : ''} onClick={() => setView('TOP')}>TOP</button>
            <button className={view === 'FRONT' ? 'active' : ''} onClick={() => setView('FRONT')}>FRONT</button>
            <button className={view === 'RIGHT' ? 'active' : ''} onClick={() => setView('RIGHT')}>RIGHT</button>
            {isTechnicalMode && (
              <button className={view === 'ALL' ? 'active' : ''} onClick={() => setView('ALL')}>ALL</button>
            )}
          </div>
        </div>

        {isTechnicalMode && (
          <div className="control-section">
            <label>Export</label>
            <button onClick={handlePrint} style={{ background: '#4CAF50', color: 'white' }}>
              Export PDF
            </button>
          </div>
        )}
      </div>

      <div className="viewer-container">
        <div style={{ display: isTechnicalMode ? 'none' : 'block', width: '100%', height: '100%' }}>
          <Viewer view={view as 'ISO' | 'TOP' | 'FRONT' | 'RIGHT'} modelUrl={currentModel} />
        </div>
        <div style={{ display: isTechnicalMode ? 'block' : 'none', width: '100%', height: '100%' }}>
          <TechnicalViewer view={view} modelUrl={currentModel} />
        </div>
      </div>
    </div>
  );
}

export default App;
