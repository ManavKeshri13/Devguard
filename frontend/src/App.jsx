import React, { useState, useCallback, useEffect } from 'react';
import './App.css';
import Header from './components/Header.jsx';
import ToolCard from './components/ToolCard.jsx';
import RecommendationsPanel from './components/RecommendationsPanel.jsx';
import FixConsole from './components/FixConsole.jsx';
import SystemInfo from './components/SystemInfo.jsx';
import ProjectSelector from './components/ProjectSelector.jsx';
import ExportModal from './components/ExportModal.jsx';
import {
  fetchRecommend,
  fetchProjectRecommend,
  triggerFix,
  triggerProjectFix,
  fetchProjects,
} from './api.js';

const TOOLS = ['python', 'node', 'npm', 'git'];

function HealthSummary({ analysis }) {
  if (!analysis) return null;
  const total  = Object.keys(analysis).length;
  const ok     = Object.values(analysis).filter(v => v.status === 'ok').length;
  const issues = total - ok;
  const score  = Math.round((ok / total) * 100);
  const colour = score === 100 ? '#10b981' : score >= 50 ? '#f59e0b' : '#ef4444';

  return (
    <div className="health-summary card fade-in-up">
      <div className="hs-score-wrap">
        <svg className="hs-ring" viewBox="0 0 80 80">
          <circle cx="40" cy="40" r="34" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8"/>
          <circle
            cx="40" cy="40" r="34"
            fill="none"
            stroke={colour}
            strokeWidth="8"
            strokeDasharray={`${2 * Math.PI * 34}`}
            strokeDashoffset={`${2 * Math.PI * 34 * (1 - score / 100)}`}
            strokeLinecap="round"
            transform="rotate(-90 40 40)"
            style={{ transition: 'stroke-dashoffset 1s ease, stroke 0.5s ease' }}
          />
        </svg>
        <div className="hs-score-label">
          <span className="hs-score-num" style={{ color: colour }}>{score}</span>
          <span className="hs-score-pct">%</span>
        </div>
      </div>
      <div className="hs-info">
        <h2 className="hs-title">Health Score</h2>
        <p className="hs-subtitle">
          {ok} of {total} tools are up to date
          {issues > 0 && <> · <span style={{ color: colour }}>{issues} issue{issues > 1 ? 's' : ''} found</span></>}
        </p>
      </div>
    </div>
  );
}

export default function App() {
  const [scanning,        setScanning]        = useState(false);
  const [scan,            setScan]            = useState(null);
  const [analysis,        setAnalysis]        = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [fixing,          setFixing]          = useState(false);
  const [consoleLogs,     setConsoleLogs]     = useState([]);
  const [consoleOpen,     setConsoleOpen]     = useState(false);
  const [error,           setError]           = useState(null);
  const [lastScanned,     setLastScanned]     = useState(null);
  const [showExport,      setShowExport]      = useState(false);

  // Project state
  const [projects,        setProjects]        = useState([]);
  const [activeProjectId, setActiveProjectId] = useState(null);  // null = global

  const activeProject = projects.find(p => p.id === activeProjectId) || null;

  const addLog = (text, type = 'info') =>
    setConsoleLogs(prev => [...prev, { text, type }]);

  // Load saved projects on mount
  const loadProjects = useCallback(async () => {
    try {
      const res = await fetchProjects();
      if (res.success) setProjects(res.data);
    } catch (_) {}
  }, []);

  useEffect(() => { loadProjects(); }, [loadProjects]);

  // Core scan — uses project-specific or global endpoint
  const runScan = useCallback(async (projectId = activeProjectId) => {
    setScanning(true);
    setError(null);
    try {
      const res = projectId
        ? await fetchProjectRecommend(projectId)
        : await fetchRecommend();

      setScan(res.scan);
      setAnalysis(res.analysis);
      setRecommendations(res.data);
      setLastScanned(new Date().toLocaleTimeString());
    } catch (err) {
      setError(`Scan failed: ${err.message}. Make sure the Flask API is running on port 5000.`);
    } finally {
      setScanning(false);
    }
  }, [activeProjectId]);

  // When user selects a project, switch context and re-scan
  const handleSelectProject = useCallback((projectId) => {
    setActiveProjectId(projectId);
    setAnalysis(null);
    setRecommendations(null);
    setScan(null);
    // Small delay so state clears before scan starts
    setTimeout(() => runScan(projectId), 50);
  }, [runScan]);

  const runFix = useCallback(async (tool) => {
    setFixing(true);
    setConsoleLogs([]);
    setConsoleOpen(true);

    const tools = tool ? [tool] : null;
    addLog(`Starting fix for <strong>${tool ?? 'all tools'}</strong>…`, 'command');

    try {
      const res = activeProjectId
        ? await triggerProjectFix(activeProjectId, tools)
        : await triggerFix(tools);

      if (res.success) {
        res.results.forEach(r => {
          if (!r.approved)      addLog(`Skipped: ${r.tool}`, 'info');
          else if (r.success)   addLog(`✅ ${r.tool} fixed successfully`, 'success');
          else                  addLog(`❌ ${r.tool} fix failed: ${r.error || 'unknown error'}`, 'error');
          if (r.output)         addLog(r.output.slice(0, 300), 'info');
        });
        addLog('Fix complete. Re-scanning…', 'info');
        await runScan(activeProjectId);
      } else {
        addLog(`Error: ${res.error}`, 'error');
      }
    } catch (err) {
      addLog(`Error: ${err.message}`, 'error');
    } finally {
      setFixing(false);
    }
  }, [activeProjectId, runScan]);

  const displayAnalysis = analysis ?? (scanning
    ? Object.fromEntries(TOOLS.map(t => [t, { status: 'loading' }]))
    : null);

  return (
    <div className="app">
      <Header
        onScan={() => runScan(activeProjectId)}
        scanning={scanning}
        activeProject={activeProject}
        onExport={scan ? () => setShowExport(true) : null}
      />

      <main className="app-main">
        {error && (
          <div className="error-banner fade-in-up">
            <span>⚠️</span>
            <span>{error}</span>
            <button className="btn btn-ghost" style={{ padding: '4px 10px', fontSize: '0.78rem' }}
              onClick={() => setError(null)}>✕</button>
          </div>
        )}

        {/* Always show project selector + main content side by side */}
        <div className="app-layout">
          {/* Left column — project selector + system info */}
          <aside className="left-col">
            <ProjectSelector
              projects={projects}
              activeProjectId={activeProjectId}
              onSelectProject={handleSelectProject}
              onProjectsChanged={loadProjects}
              scanning={scanning}
            />
            {displayAnalysis && <HealthSummary analysis={analysis} />}
            <SystemInfo scan={scan} />
            {lastScanned && (
              <p className="last-scanned">Last scanned at {lastScanned}</p>
            )}
          </aside>

          {/* Right column — tool cards + recommendations */}
          <div className="right-col">
            {/* Welcome / no data state */}
            {!displayAnalysis && !error && (
              <div className="welcome fade-in-up">
                <div className="welcome-icon">🛡️</div>
                <h2 className="welcome-title">
                  {activeProject
                    ? `Ready to scan "${activeProject.name}"`
                    : 'Ready to scan your environment'}
                </h2>
                <p className="welcome-sub">
                  {activeProject
                    ? `Click Run Scan to check your system against ${activeProject.name}'s requirements.`
                    : 'Select a project on the left, or click Run Scan to use global rules.'}
                </p>
                <button id="btn-scan-welcome" className="btn btn-primary welcome-btn"
                  onClick={() => runScan(activeProjectId)} disabled={scanning}>
                  ⚡ Run Scan Now
                </button>
                <p className="welcome-note">
                  Make sure the Flask API is running: <code>python api.py</code>
                </p>
              </div>
            )}

            {/* Dashboard */}
            {displayAnalysis && (
              <>
                {/* Project context banner */}
                {activeProject && (
                  <div className="project-context-banner fade-in-up">
                    <span className="pcb-icon">📁</span>
                    <div className="pcb-info">
                      <span className="pcb-name">{activeProject.name}</span>
                      {activeProject.description && (
                        <span className="pcb-desc">{activeProject.description}</span>
                      )}
                    </div>
                    <span className="pcb-mode">Project mode</span>
                  </div>
                )}

                {/* Tool cards */}
                <section className="section">
                  <h2 className="section-title">
                    {activeProject
                      ? `${activeProject.name} — Required Tools`
                      : 'Environment Status'}
                  </h2>
                  <div className="tools-grid">
                    {TOOLS.map(tool => (
                      <ToolCard
                        key={tool}
                        tool={tool}
                        info={displayAnalysis[tool]}
                        onFix={runFix}
                        fixing={fixing}
                      />
                    ))}
                  </div>
                </section>

                {/* Recommendations */}
                <section className="section">
                  <RecommendationsPanel
                    recommendations={recommendations}
                    onFix={runFix}
                    fixing={fixing}
                  />
                </section>
              </>
            )}
          </div>
        </div>
      </main>

      <FixConsole
        logs={consoleLogs}
        visible={consoleOpen}
        onClose={() => setConsoleOpen(false)}
      />

      {showExport && (
        <ExportModal
          scan={scan}
          onClose={() => setShowExport(false)}
        />
      )}

      <footer className="app-footer">
        <span>DevGuard</span>
        <span className="footer-dot">·</span>
        <span>{activeProject ? `Project: ${activeProject.name}` : 'Global Mode'}</span>
        {!consoleOpen && consoleLogs.length > 0 && (
          <button className="btn btn-ghost footer-console-btn"
            onClick={() => setConsoleOpen(true)}>
            📟 Show Console
          </button>
        )}
      </footer>
    </div>
  );
}
