import React from 'react';
import './ToolCard.css';

const TOOL_META = {
  python: { icon: '🐍', label: 'Python',  color: '#3b82f6' },
  node:   { icon: '⬡',  label: 'Node.js', color: '#10b981' },
  npm:    { icon: '📦', label: 'npm',     color: '#f59e0b' },
  git:    { icon: '⎇',  label: 'Git',     color: '#a78bfa' },
};

const STATUS_CONFIG = {
  ok:       { badge: 'badge-ok',       label: 'OK',        glow: 'glow-green' },
  outdated: { badge: 'badge-outdated', label: 'Outdated',  glow: 'glow-amber' },
  missing:  { badge: 'badge-missing',  label: 'Missing',   glow: 'glow-red'   },
  loading:  { badge: 'badge-loading',  label: 'Scanning…', glow: ''           },
};

export default function ToolCard({ tool, info, onFix, fixing }) {
  const meta   = TOOL_META[tool]   || { icon: '🔧', label: tool, color: '#94a3b8' };
  const status = info?.status || 'loading';
  const cfg    = STATUS_CONFIG[status] || STATUS_CONFIG.loading;

  const canFix = status === 'outdated' || status === 'missing';
  const needsUpgrade = status === 'ok' && info?.needs_upgrade;

  return (
    <div className={`tool-card card fade-in-up ${cfg.glow}`}>
      {/* Top row */}
      <div className="tc-header">
        <div className="tc-icon" style={{ '--tool-color': meta.color }}>
          {meta.icon}
        </div>
        <div className="tc-title-group">
          <h3 className="tc-title">{meta.label}</h3>
          <span className={`badge ${cfg.badge}`}>
            {status === 'loading' ? <span className="spin" style={{fontSize:'0.7rem'}}>⟳</span> : null}
            {cfg.label}
          </span>
        </div>
      </div>

      {/* Version info */}
      <div className="tc-body">
        <div className="tc-row">
          <span className="tc-key">Installed</span>
          <span className="tc-val mono">{info?.current ?? '—'}</span>
        </div>
        <div className="tc-row">
          <span className="tc-key">Minimum</span>
          <span className="tc-val mono">{info?.min_required ?? '—'}</span>
        </div>
        <div className="tc-row">
          <span className="tc-key">Recommended</span>
          <span className="tc-val mono">{info?.recommended ?? '—'}</span>
        </div>
      </div>

      {/* Progress bar (ok/outdated only) */}
      {info?.current && (
        <div className="tc-bar-wrap">
          <div
            className={`tc-bar-fill ${canFix ? 'bar-danger' : 'bar-ok'}`}
            style={{ width: canFix ? '35%' : needsUpgrade ? '70%' : '100%' }}
          />
        </div>
      )}

      {/* Action */}
      <div className="tc-footer">
        {canFix ? (
          <button
            id={`btn-fix-${tool}`}
            className="btn btn-success tc-fix-btn"
            onClick={() => onFix(tool)}
            disabled={fixing}
          >
            {fixing ? <><span className="spin">⟳</span> Fixing…</> : '⚡ Fix Now'}
          </button>
        ) : needsUpgrade ? (
          <button
            id={`btn-upgrade-${tool}`}
            className="btn btn-ghost tc-fix-btn"
            onClick={() => onFix(tool)}
            disabled={fixing}
          >
            {fixing ? <><span className="spin">⟳</span> Upgrading…</> : '⬆ Upgrade'}
          </button>
        ) : (
          <span className="tc-all-good">All good ✓</span>
        )}
      </div>
    </div>
  );
}
