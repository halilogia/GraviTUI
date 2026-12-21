# GraviTUI

> **Zero-dependency, 24-bit TrueColor Pure Python 3 TUI framework with flicker-free diff rendering, Flexbox layout, software 3D rasterization, and an interactive app hub.**

[![Release](https://img.shields.io/badge/Release-v1.0.0-success.svg?style=flat-square&logo=github)](https://github.com/halilogia/GraviTUI/releases/tag/v1.0.0)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=flat-square)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20(Zero%20Deps)-3776AB?style=flat-square&logo=python&logoColor=white)](gravitui/__init__.py)
[![Terminal](https://img.shields.io/badge/Terminal-24--bit%20TrueColor-ff9f1c?style=flat-square)](gravitui/core)

---

## Preview

![GraviTUI Preview](screenshots/preview.png)

## Features

- **Diff-Based Rendering (`DiffWriter`):** Writes only changed terminal cells with cursor jumps for flicker-free, high-FPS updates.
- **Flexbox-Style Layout (`Layout`):** Supports `VERTICAL` / `HORIZONTAL` splits with `Percentage`, `Length`, `Ratio`, `Min`, `Max`, and `Fill` constraints.
- **Rich Widget Set (`gravitui/widgets/`):** `Block` (`ROUNDED`, `DOUBLE`), `Paragraph` (`Span`/`Line`, word wrap), `ListWidget`, `TableWidget`, `Gauge`, `Tabs`, `Popup`, `Modal`, `TextInput`, `Scrollbar`, `Sparkline`, `BarChart`, and `LineChart` (2×4 Braille sub-pixel canvas).
- **Visual Extensions (`gravitui/extensions/`):**
  - `Canvas3D` — Software 3D rasterizer with Z-buffer, flat shading, and Euler/Quaternion transforms.
  - `ParticleFX` — Particle systems, screen shake, and glitch effects.
  - `TileMap` & `Tree` — Layered tile maps and collapsible tree views.
  - `ProceduralFlower`, `CyberEye`, `Pennywise` — Procedural ASCII/TrueColor art & animation engines.
  - `BlackHole` — Interstellar Gargantua simulation (Aurum palette, gravitational lensing, photon ring, Doppler beaming, Keplerian plasma disk).
- **Zero External Dependencies:** Pure Python 3 standard library (`msvcrt`/`ctypes` on Windows VT100 + UTF-8).

## Tech Stack

- **Language:** Python 3.9+ (verified on Python 3.13)
- **Dependencies:** None (100% Python standard library)
- **Testing:** `unittest` (`tests/` — buffer, diff, layout, widgets, 3D canvas, extensions, and apps)

## Installation & Quick Start

```bash
git clone https://github.com/halilogia/GraviTUI.git
cd GraviTUI

# Optional: editable install exposing the `gravitui` CLI command (zero deps)
pip install -e .
gravitui

# Or run the single-process in-process TUI Hub directly
python run_hub.py

# Or launch a specific app/demo directly
python run_hub.py monopoly   # Monopoly + 100k Monte Carlo heatmap
python run_hub.py dice       # 3D RPG Dice Roller (d4-d100)
python run_hub.py office     # Office Manager Tycoon
python run_hub.py stardew    # Stardew Valley TUI farming RPG
python run_hub.py tree       # Claude Agent Tree TUI
python run_hub.py disk       # GitHub Disk Analyzer (Recycle Bin-safe cleanup)
python run_hub.py guard      # RepoGuard Scanner (secret/PII/hygiene)
python run_hub.py blackhole  # Interstellar Gargantua black hole
```

On Windows, you can also run `run.bat`, `run.ps1`, or `Launch.exe`.

### Running Tests

```bash
python -m unittest discover -s tests
```

## Included Apps & Examples

| Type | Path | Description |
| :--- | :--- | :--- |
| App | `apps/rpg_dice/main.py` | 3D polyhedral RPG dice (`d4`–`d100`), Euler rotation, DC checks |
| App | `apps/office_manager/main.py` | 24-bit office map, autonomous employee state machines, economy |
| App | `apps/monopoly/main.py` | Classic Monopoly + 100,000-game Monte Carlo probability heatmap |
| App | `apps/stardew_valley/main.py` | Farming RPG with 4 seasons, crops, tools, fishing, and JSON saves |
| App | `apps/claude_agent_tree/main.py` | Antigravity / Claude Code task tree and subagent telemetry viewer |
| App | `apps/github_disk/main.py` | Disk usage analyzer (GB) and Recycle Bin-safe junk folder cleanup |
| App | `apps/repo_guard/main.py` | Secret, PII, and repository hygiene scanner with git history checks |
| Example | `examples/01_hello_gravitui.py` | Minimal GraviTUI hello world |
| Example | `examples/02_3d_polyhedron.py` | Z-buffer software rasterizer & spinning 3D d20 |
| Example | `examples/03_dashboard.py` | Live telemetry dashboard with Flexbox layout |
| Example | `examples/04_office_mini.py` | Compact office simulation demo |
| Example | `examples/05_procedural_flower.py` | Sub-pixel procedural lily growth simulator |
| Example | `examples/06_cyber_eye.py` | Character-matrix cyber eye with autonomous gaze tracking |
| Example | `examples/07_interstellar_black_hole.py` | Gargantua black hole with lensing, photon ring & Miller time ratio |
| Example | `examples/08_pennywise.py` | Procedural character-matrix Pennywise portrait & red balloon |

## Project Structure

```text
.
├── run_hub.py          # Interactive TUI launcher for all apps & examples
├── gravitui/
│   ├── __init__.py     # Public framework exports
│   ├── app.py          # Application loop abstraction
│   ├── core/           # Color, Style, Cell, Buffer, DiffWriter, Terminal, input
│   ├── layout/         # Rect, Constraint, Layout solver
│   ├── widgets/        # Block, Paragraph, List, Table, Gauge, Tabs, Modal, Input, Charts
│   └── extensions/     # Canvas3D, ParticleFX, TileMap, Tree, BlackHole, Eye, Flower, Pennywise
├── pyproject.toml      # Zero-dependency PEP 621 package (`gravitui` CLI)
├── apps/               # Full TUI applications & games
├── examples/           # Focused demos and visual effects
├── tests/              # Unit & integration test suite
└── LICENSE             # GNU General Public License v3.0
```

## Documentation

| Document | Description |
| :--- | :--- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layers, rendering pipeline, core types, and layout solver |
| [DESIGN.md](DESIGN.md) | Visual constitution: 24-bit palette, typography, spacing, components |
| [ROADMAP.md](ROADMAP.md) | Release milestones (`v0.1` → `v0.4`) |
| [CHANGELOG.md](CHANGELOG.md) | Keep a Changelog + SemVer records |
| [KNOWLEDGE.md](KNOWLEDGE.md) | Architectural invariants (ADR) and gotchas |
| [TASKS.md](TASKS.md) | Active sprint, backlog, and completed items |
| [AGENTS.md](AGENTS.md) | Agent rules and verification commands |

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](LICENSE) for details.
