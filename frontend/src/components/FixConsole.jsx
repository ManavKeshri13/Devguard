import React, { useEffect, useRef } from 'react';
import './FixConsole.css';

export default function FixConsole({ logs, visible, onClose }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  if (!visible) return null;

  return (
    <div className="console-overlay fade-in-up">
      <div className="console-card card">
        <div className="console-titlebar">
          <div className="console-dots">
            <span className="dot dot-red"   onClick={onClose}/>
            <span className="dot dot-amber"/>
            <span className="dot dot-green"/>
          </div>
          <span className="console-title mono">devguard — auto-fix console</span>
          <button id="btn-close-console" className="console-close btn btn-ghost" onClick={onClose}>✕</button>
        </div>

        <div className="console-body">
          {logs.length === 0 ? (
            <p className="console-idle mono">Waiting for fix commands…<span className="cursor-blink">▍</span></p>
          ) : (
            logs.map((log, i) => (
              <div key={i} className={`console-line mono ${log.type}`}>
                <span className="console-prompt">{'>'}</span>
                <span dangerouslySetInnerHTML={{ __html: log.text }}/>
              </div>
            ))
          )}
          <div ref={endRef}/>
        </div>
      </div>
    </div>
  );
}
