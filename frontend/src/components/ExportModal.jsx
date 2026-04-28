import React, { useState } from 'react';
import './ExportModal.css';

export default function ExportModal({ scan, onClose }) {
  const [path,        setPath]        = useState('');
  const [name,        setName]        = useState('');
  const [description, setDescription] = useState('');
  const [overwrite,   setOverwrite]   = useState(false);
  const [loading,     setLoading]     = useState(false);
  const [result,      setResult]      = useState(null);   // { ok, message, file }
  const [error,       setError]       = useState('');

  const handleExport = async () => {
    if (!path.trim()) { setError('Please enter a project folder path.'); return; }
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const res = await fetch('http://localhost:5000/api/export', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ path: path.trim(), name, description, overwrite }),
      });
      const data = await res.json();
      if (data.success) {
        setResult({ ok: true, message: data.message, file: data.file });
      } else {
        setError(data.error || 'Export failed.');
      }
    } catch (err) {
      setError(`Network error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-box card" onClick={e => e.stopPropagation()}>

        {/* Title bar */}
        <div className="modal-header">
          <div className="modal-title-group">
            <span className="modal-icon">📸</span>
            <div>
              <h2 className="modal-title">Export Environment Snapshot</h2>
              <p className="modal-subtitle">Capture your working versions into a devguard.json</p>
            </div>
          </div>
          <button id="btn-close-export" className="btn btn-ghost modal-close" onClick={onClose}>✕</button>
        </div>

        {/* Current scan preview */}
        {scan && (
          <div className="modal-scan-preview">
            <p className="preview-label">Detected on this machine</p>
            <div className="preview-grid">
              {['python','node','npm','git'].map(t => (
                <div key={t} className="preview-chip">
                  <span className="preview-tool">{t}</span>
                  <span className={`preview-ver ${scan[t] ? '' : 'missing'}`}>
                    {scan[t] || 'not found'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Form */}
        <div className="modal-form">
          <label className="modal-label">
            Project folder path <span className="req">*</span>
            <input
              id="input-export-path"
              className="modal-input"
              placeholder="C:\Users\you\my-project"
              value={path}
              onChange={e => setPath(e.target.value)}
              autoFocus
            />
          </label>

          <label className="modal-label">
            Project name (optional)
            <input
              id="input-export-name"
              className="modal-input"
              placeholder="My Awesome App"
              value={name}
              onChange={e => setName(e.target.value)}
            />
          </label>

          <label className="modal-label">
            Description (optional)
            <input
              id="input-export-desc"
              className="modal-input"
              placeholder="Full-stack app — requires Node 20 and Python 3.11"
              value={description}
              onChange={e => setDescription(e.target.value)}
            />
          </label>

          <label className="modal-toggle">
            <input
              type="checkbox"
              checked={overwrite}
              onChange={e => setOverwrite(e.target.checked)}
            />
            <span>Overwrite existing devguard.json</span>
          </label>
        </div>

        {/* Error */}
        {error && <p className="modal-error">⚠️ {error}</p>}

        {/* Success */}
        {result?.ok && (
          <div className="modal-success">
            <p className="success-title">✅ Snapshot exported!</p>
            <code className="success-file">{result.file}</code>
            <div className="success-steps">
              <p className="success-step-heading">Share with your team:</p>
              <ol>
                <li>Commit & push <code>devguard.json</code> to your repo</li>
                <li>Teammate clones the repo</li>
                <li>They run DevGuard → Add Project → paste the folder path</li>
                <li>DevGuard compares their system to yours and fixes mismatches</li>
              </ol>
            </div>
          </div>
        )}

        {/* Actions */}
        {!result?.ok && (
          <div className="modal-actions">
            <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
            <button
              id="btn-confirm-export"
              className="btn btn-primary"
              onClick={handleExport}
              disabled={loading || !path.trim()}
            >
              {loading ? <><span className="spin">⟳</span> Exporting…</> : '📸 Export Snapshot'}
            </button>
          </div>
        )}
        {result?.ok && (
          <div className="modal-actions">
            <button className="btn btn-success" onClick={onClose}>Done</button>
          </div>
        )}
      </div>
    </div>
  );
}
