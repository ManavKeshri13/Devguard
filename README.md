# DevGuard 🛡️

> **Automated developer environment scanner & fixer.**  
> Eliminate the "it works on my machine" problem — get new developers ready in minutes.

---

## Architecture

```
DevGuard Pipeline (5 stages)
─────────────────────────────────────────────────────────────
  [1] Scanner   →  Collect raw system data (Python, Node, Git)
  [2] Analyzer  →  Compare against rules.json  →  ok / outdated / missing
  [3] Recommender → Generate platform-aware fix instructions
  [4] Auto-Fix  →  Execute fixes (with mandatory y/N confirmation)
  [5] Report    →  CLI pretty-print  OR  React web dashboard
```

## Directory Structure

```
devguard/
├── scanner/
│   ├── system_scan.py      # Orchestrator — merges all scanner results
│   ├── check_python.py     # Python version detection
│   ├── check_node.py       # Node.js + npm version detection
│   └── check_git.py        # Git detection
├── analyzer/
│   ├── rules.json          # Min/recommended version rules
│   └── analyzer.py         # Semver comparison engine
├── ai_engine/
│   └── recommender.py      # Platform-aware recommendation generator
├── fixer/
│   └── auto_fix.py         # Auto-fix engine (safety-prompted)
├── utils/
│   └── command_runner.py   # Safe subprocess wrapper
├── frontend/               # React + Vite dashboard
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── components/
│           ├── Header.jsx
│           ├── ToolCard.jsx
│           ├── RecommendationsPanel.jsx
│           ├── FixConsole.jsx
│           └── SystemInfo.jsx
├── cli.py                  # CLI entry point
├── api.py                  # Flask REST API
└── requirements.txt
```

---

## Quick Start

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Use the CLI

```bash
# Show full report
python cli.py report

# Just scan
python cli.py scan

# Analyze versions
python cli.py analyze

# Get recommendations
python cli.py recommend

# Run auto-fix (with y/n safety prompts)
python cli.py fix
```

### 3. Launch the Web Dashboard

**Terminal 1 — Flask API:**
```bash
python api.py
# Running on http://localhost:5000
```

**Terminal 2 — React dev server:**
```bash
cd frontend
npm run dev
# Running on http://localhost:5173
```

Then open **http://localhost:5173** in your browser.

---

## CLI Commands

| Command | Description |
|---|---|
| `python cli.py scan` | Print raw system scan as JSON |
| `python cli.py analyze` | Show status of each tool (ok/outdated/missing) |
| `python cli.py recommend` | Print actionable fix recommendations |
| `python cli.py fix` | Full pipeline with interactive auto-fix |
| `python cli.py report` | Full styled report (banner + analysis + recommendations) |
| `python cli.py serve` | Start the Flask API server |

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | API liveness check |
| GET | `/api/scan` | Raw system scan JSON |
| GET | `/api/analyze` | Analysis results |
| GET | `/api/recommend` | Recommendations list |
| POST | `/api/fix` | Trigger auto-fix (body: `{"confirmed": true, "tools": ["node"]}`) |

---

## Safety Features

- **CLI**: Every fix command is shown before execution with a `[y/N]` prompt. Default is **No**.
- **API**: The `/api/fix` endpoint requires `{ "confirmed": true }` in the request body.
- Commands are never executed silently or automatically.

---

## Environment Rules (`analyzer/rules.json`)

```json
{
  "python": { "min_version": "3.9.0",  "recommended": "3.12.0", "required": true  },
  "node":   { "min_version": "18.0.0", "recommended": "20.0.0", "required": false },
  "npm":    { "min_version": "9.0.0",  "recommended": "10.0.0", "required": false },
  "git":    { "min_version": "2.30.0", "recommended": "2.43.0", "required": true  }
}
```

Modify this file to match your project's requirements.

---

## Platform Support

| OS | Python | Node.js | Git |
|---|---|---|---|
| Windows | `winget` | `winget` | `winget` |
| Linux (Debian/Ubuntu) | `apt` | NodeSource + `apt` | `apt` |
| macOS | `brew` | `brew` | `brew` |

---

## Tech Stack

- **Backend**: Python 3.9+ · Flask · subprocess
- **Frontend**: React 18 · Vite · Vanilla CSS
- **Config**: JSON rules

---

*Made with ❤️ — stop saying "it works on my machine".*
