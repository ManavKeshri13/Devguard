import React from 'react';
import './SystemInfo.css';

export default function SystemInfo({ scan }) {
  if (!scan) return null;

  const items = [
    { key: 'OS',           val: scan.os },
    { key: 'Architecture', val: scan.arch },
    { key: 'OS Version',   val: scan.os_version },
  ];

  return (
    <div className="sysinfo card fade-in-up">
      <h2 className="sysinfo-heading">System Info</h2>
      <ul className="sysinfo-list">
        {items.map(({ key, val }) => (
          <li key={key} className="sysinfo-row">
            <span className="sysinfo-key">{key}</span>
            <span className="sysinfo-val mono">{val || '—'}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
