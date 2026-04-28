import React, { useState } from 'react';
import './ProjectSelector.css';
import { addProject, deleteProject, initProject } from '../api.js';

export default function ProjectSelector({
  projects,
  activeProjectId,
  onSelectProject,
  onProjectsChanged,
  scanning,
}) {
  const [showAdd,    setShowAdd]    = useState(false);
  const [pathInput,  setPathInput]  = useState('');
  const [addError,   setAddError]   = useState('');
  const [addLoading, setAddLoading] = useState(false);
  const [initMode,   setInitMode]   = useState(false);

  const handleAdd = async () => {
    if (!pathInput.trim()) return;
    setAddLoading(true);
    setAddError('');
    try {
      if (initMode) {
        // Create devguard.json first, then register
        await initProject(pathInput.trim());
      }
      await addProject(pathInput.trim());
      setPathInput('');
      setShowAdd(false);
      setInitMode(false);
      onProjectsChanged();
    } catch (err) {
      setAddError(err.message);
    } finally {
      setAddLoading(false);
    }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await deleteProject(id);
      if (activeProjectId === id) onSelectProject(null);
      onProjectsChanged();
    } catch (_) {}
  };

  return (
    <div className="proj-selector card">
      {/* Header */}
      <div className="proj-header">
        <span className="proj-heading">Projects</span>
        <button
          id="btn-add-project"
          className="btn btn-ghost proj-add-btn"
          onClick={() => { setShowAdd(s => !s); setAddError(''); }}
        >
          {showAdd ? '✕' : '＋ Add'}
        </button>
      </div>

      {/* Add project form */}
      {showAdd && (
        <div className="proj-add-form">
          <input
            id="input-project-path"
            className="proj-path-input"
            placeholder="C:\Users\you\my-project"
            value={pathInput}
            onChange={e => setPathInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleAdd()}
            autoFocus
          />

          <label className="proj-init-toggle">
            <input
              type="checkbox"
              checked={initMode}
              onChange={e => setInitMode(e.target.checked)}
            />
            <span>Create devguard.json if it doesn't exist</span>
          </label>

          {addError && <p className="proj-error">{addError}</p>}

          <div className="proj-form-actions">
            <button
              id="btn-confirm-add-project"
              className="btn btn-primary proj-confirm-btn"
              onClick={handleAdd}
              disabled={addLoading || !pathInput.trim()}
            >
              {addLoading ? <><span className="spin">⟳</span> Adding…</> : 'Add Project'}
            </button>
          </div>

          <p className="proj-hint">
            The folder must contain a <code>devguard.json</code> file
            (or check the box above to create one automatically).
          </p>
        </div>
      )}

      {/* Global option */}
      <button
        id="btn-select-global"
        className={`proj-item ${!activeProjectId ? 'proj-item-active' : ''}`}
        onClick={() => onSelectProject(null)}
        disabled={scanning}
      >
        <span className="proj-item-icon">🌐</span>
        <div className="proj-item-body">
          <span className="proj-item-name">Global (Default)</span>
          <span className="proj-item-path">Uses global rules.json</span>
        </div>
        {!activeProjectId && <span className="proj-active-dot" />}
      </button>

      {/* Project list */}
      {projects.length === 0 ? (
        <p className="proj-empty">No projects yet. Add one above.</p>
      ) : (
        <ul className="proj-list">
          {projects.map(proj => (
            <li key={proj.id}>
              <button
                id={`btn-select-project-${proj.id}`}
                className={`proj-item ${activeProjectId === proj.id ? 'proj-item-active' : ''}`}
                onClick={() => onSelectProject(proj.id)}
                disabled={scanning}
              >
                <span className="proj-item-icon">📁</span>
                <div className="proj-item-body">
                  <span className="proj-item-name">{proj.name}</span>
                  <span className="proj-item-path" title={proj.path}>
                    {proj.path.length > 32
                      ? '…' + proj.path.slice(-30)
                      : proj.path}
                  </span>
                </div>
                {activeProjectId === proj.id && <span className="proj-active-dot" />}
                <button
                  className="proj-delete-btn"
                  onClick={e => handleDelete(e, proj.id)}
                  title="Remove project"
                >✕</button>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
