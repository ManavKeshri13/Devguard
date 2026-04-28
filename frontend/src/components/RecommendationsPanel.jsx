import React from 'react';
import './RecommendationsPanel.css';

const SEV_CONFIG = {
  info:    { icon: '✅', cls: 'rec-info'    },
  warning: { icon: '⚠️',  cls: 'rec-warning' },
  error:   { icon: '❌', cls: 'rec-error'   },
};

export default function RecommendationsPanel({ recommendations, onFix, fixing }) {
  if (!recommendations || recommendations.length === 0) {
    return (
      <div className="rec-panel card fade-in-up">
        <h2 className="rec-heading">Recommendations</h2>
        <div className="rec-empty">
          <span className="rec-empty-icon">🎉</span>
          <p>Your environment looks perfect!</p>
          <p className="rec-empty-sub">Run a scan to check for issues.</p>
        </div>
      </div>
    );
  }

  const issues = recommendations.filter(r => r.status !== 'ok' || r.needs_upgrade);
  const allGood = recommendations.filter(r => r.status === 'ok' && !r.needs_upgrade);

  return (
    <div className="rec-panel card fade-in-up">
      <div className="rec-header-row">
        <h2 className="rec-heading">Recommendations</h2>
        {issues.length > 0 && (
          <button
            id="btn-fix-all"
            className="btn btn-danger rec-fix-all"
            onClick={() => onFix(null)}
            disabled={fixing}
          >
            {fixing
              ? <><span className="spin">⟳</span> Fixing All…</>
              : `⚡ Fix All (${issues.length})`}
          </button>
        )}
      </div>

      <ul className="rec-list">
        {recommendations.map((rec) => {
          const cfg = SEV_CONFIG[rec.severity] || SEV_CONFIG.info;
          return (
            <li key={rec.tool} className={`rec-item ${cfg.cls}`}>
              <div className="rec-item-top">
                <span className="rec-icon">{cfg.icon}</span>
                <p className="rec-message">{rec.message}</p>
              </div>
              {rec.fix_command && (
                <div className="rec-cmd-row">
                  <code className="rec-cmd mono">{rec.fix_command}</code>
                  {(rec.status !== 'ok' || rec.needs_upgrade) && (
                    <button
                      id={`btn-rec-fix-${rec.tool}`}
                      className="btn btn-success rec-apply-btn"
                      onClick={() => onFix(rec.tool)}
                      disabled={fixing}
                    >
                      Apply
                    </button>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ul>

      {allGood.length > 0 && issues.length > 0 && (
        <p className="rec-footer-note">
          {allGood.length} tool{allGood.length > 1 ? 's' : ''} already up to date.
        </p>
      )}
    </div>
  );
}
