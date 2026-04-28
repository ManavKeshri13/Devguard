import React from 'react';
import './Header.css';

export default function Header({ onScan, scanning, activeProject, onExport }) {
  return (
    <header className="header">
      <div className="header-inner">
        <div className="header-brand">
          <div className="brand-icon">
            <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
              <path d="M14 2L3 8v12l11 6 11-6V8L14 2z"
                stroke="url(#grad)" strokeWidth="1.5" fill="none"/>
              <path d="M14 7l-7 4v6l7 3.5L21 17v-6l-7-4z"
                fill="url(#grad)" opacity="0.6"/>
              <circle cx="14" cy="14" r="3" fill="white" opacity="0.9"/>
              <defs>
                <linearGradient id="grad" x1="3" y1="2" x2="25" y2="26">
                  <stop offset="0%" stopColor="#3b82f6"/>
                  <stop offset="100%" stopColor="#06b6d4"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <div>
            <h1 className="brand-name">DevGuard</h1>
            <p className="brand-tagline">
              {activeProject
                ? <span className="tagline-project">📁 {activeProject.name}</span>
                : 'Environment Health Dashboard'}
            </p>
          </div>
        </div>

        <div className="header-actions">
          {activeProject && (
            <span className="header-project-pill">Project Mode</span>
          )}
          <div className="live-dot-wrapper">
            <span className={`live-dot ${scanning ? 'pulsing' : 'idle'}`}/>
            <span className="live-label">{scanning ? 'Scanning…' : 'Ready'}</span>
          </div>
          {onExport && (
            <button
              id="btn-export"
              className="btn btn-ghost"
              onClick={onExport}
              disabled={scanning}
              title="Export your environment as devguard.json"
            >
              📸 Export
            </button>
          )}
          <button
            id="btn-scan"
            className="btn btn-primary"
            onClick={onScan}
            disabled={scanning}
          >
            {scanning
              ? <><span className="spin">⟳</span> Scanning…</>
              : <><span>⚡</span> Run Scan</>
            }
          </button>
        </div>
      </div>
    </header>
  );
}
