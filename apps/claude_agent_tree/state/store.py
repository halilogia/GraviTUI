import datetime
import json
import os
import re
import sys
from typing import Callable, Dict, List, Optional

if __package__ and "." in __package__:
    from ..models.advisor_state import AdvisorState
    from ..models.agent_state import AgentState
    from ..models.fork_metrics import ConfidenceMeter, ForkMetrics
    from ..models.session_log import LogEntry
    from ..models.subagent_state import SubagentState
else:
    from models.advisor_state import AdvisorState
    from models.agent_state import AgentState
    from models.fork_metrics import ConfidenceMeter, ForkMetrics
    from models.session_log import LogEntry
    from models.subagent_state import SubagentState

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_STATE_FILE = os.path.join(_BASE_DIR, "core", "antigravity_state.json")
DEFAULT_LOG_FILE = os.path.join(_BASE_DIR, "core", "live_feed.log")

_TS_RE = re.compile(r"^\[(?:(\d{4}-\d{2}-\d{2})\s+)?(\d{2}:\d{2}:\d{2})\]\s*(.*)$")
_TAG_RE = re.compile(r"^\[([^\]]+)\]:?\s*(.*)$")
_KNOWN_SOURCES = ("fable", "jev", "opus", "worker", "explorer", "researcher", "claude", "codex", "antigravity")


class AppStore:
    def __init__(
        self,
        state_file: Optional[str] = None,
        log_file: Optional[str] = None,
    ):
        self.state_file = DEFAULT_STATE_FILE if state_file is None else state_file
        self.log_file = DEFAULT_LOG_FILE if log_file is None else log_file

        self.agent_state = AgentState()
        self.advisor_state = AdvisorState()
        self.fork_metrics = ForkMetrics()

        self.subagents: List[SubagentState] = [
            SubagentState(
                name="worker",
                model="Opus 5.5",
                effort_level="med",
                effort_blocks=2,
                role_description="edits + runs tests",
                status="running",
            ),
            SubagentState(
                name="explorer",
                model="Opus 5.5",
                effort_level="med",
                effort_blocks=2,
                role_description="reads the code",
                status="running",
            ),
            SubagentState(
                name="researcher",
                model="Opus 5.5",
                effort_level="med",
                effort_blocks=2,
                role_description="pulls the docs",
                status="running",
            ),
        ]

        self.logs: List[LogEntry] = [
            LogEntry("23:48:00", "fable", "before a plan · reading full session"),
            LogEntry("23:48:07", "jev", "retry or stop -> stop + ask", "p=0.85 sharp -> code"),
            LogEntry("23:48:09", "researcher", "found 3 doc pages"),
            LogEntry("23:48:09", "jev", "which tool -> grep", "p=0.88 sharp -> code"),
        ]

        self.status_pills: Dict[str, str] = {
            "effort": "high/medium",
            "subagents": "3/3",
            "fable": "advising",
            "jev": "1,320 forks",
        }

        self.prompt_text: str = "claude --advisor fable"
        self.cursor_visible: bool = True
        self.pulse_phase: int = 0
        self.paused: bool = False

        self._listeners: List[Callable[[], None]] = []
        self._sim_counter: int = 0
        self._last_live_lines: Optional[List[str]] = None

        self.refresh_live_state(notify=False)

    def subscribe(self, callback: Callable[[], None]):
        self._listeners.append(callback)

    def notify(self):
        for listener in self._listeners:
            try:
                listener()
            except Exception as e:
                sys.stderr.write(f"[AppStore Error] Listener notification failed: {e}\n")

    @staticmethod
    def _parse_feed_line(raw_line: str) -> LogEntry:
        text = raw_line.strip()
        time_str = "--:--:--"
        source = "live"

        ts_match = _TS_RE.match(text)
        if ts_match:
            time_str = ts_match.group(2)
            text = ts_match.group(3).strip()

        if text.startswith("│"):
            text = text.lstrip("│").strip()

        # Strip optional leading non-tag emoji/symbols before [TAG] if present
        tag_search = re.search(r"\[([A-Za-zÇĞIÖŞÜçğıöşü0-9_\- ]{2,24})\]:?\s*(.*)$", text)
        if tag_search and text.index("[") <= 4:
            raw_tag = tag_search.group(1).strip()
            rest = tag_search.group(2).strip()
            lower_tag = raw_tag.lower()
            matched_known = next((k for k in _KNOWN_SOURCES if k in lower_tag), None)
            source = matched_known or lower_tag.split()[0]
            text = rest if rest else raw_tag
        else:
            tag_match = _TAG_RE.match(text)
            if tag_match:
                source = tag_match.group(1).strip().lower()
                text = tag_match.group(2).strip() or source
            else:
                lower_text = text.lower()
                for candidate in _KNOWN_SOURCES:
                    if candidate in lower_text:
                        source = candidate
                        break

        return LogEntry(time_str, source[:10], text)

    def refresh_live_state(self, force: bool = False, notify: bool = True):
        """Loads host state from antigravity_state.json and tails last 8 lines of live_feed.log."""
        if self.state_file and os.path.isfile(self.state_file):
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    model = data.get("host_model") or data.get("model_name")
                    if model:
                        self.agent_state.model_name = str(model)
                    title = data.get("host_name") or data.get("session_title")
                    if title:
                        self.agent_state.session_title = str(title)
                    status = data.get("status")
                    if status:
                        self.agent_state.status = str(status)
                    last_updated = data.get("last_updated")
                    if last_updated:
                        self.agent_state.last_updated = str(last_updated)
                    role_desc = data.get("role_description")
                    if role_desc:
                        self.agent_state.role_description = str(role_desc)
                    elif status:
                        self.agent_state.role_description = (
                            f"{status} · {last_updated}" if last_updated else str(status)
                        )
            except (OSError, json.JSONDecodeError):
                pass

        if self.log_file and os.path.isfile(self.log_file):
            try:
                with open(self.log_file, "r", encoding="utf-8", errors="replace") as f:
                    lines = [ln.rstrip("\r\n") for ln in f if ln.strip()]
                tail = lines[-8:]
                if tail and (force or tail != self._last_live_lines):
                    self._last_live_lines = list(tail)
                    self.logs = [self._parse_feed_line(ln) for ln in tail]
            except OSError:
                pass

        if notify:
            self.notify()

    def toggle_cursor(self):
        self.cursor_visible = not self.cursor_visible
        self.notify()

    def tick_pulse(self):
        if not self.paused:
            self.pulse_phase = (self.pulse_phase + 1) % 4
            self._sim_counter += 1
        self.refresh_live_state(notify=False)
        self.notify()

    def toggle_pause(self):
        self.paused = not self.paused
        status = "paused" if self.paused else "running"
        for sub in self.subagents:
            sub.status = status
        self.notify()

    def add_log(self, tag: str, message: str, detail: str = ""):
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        self.logs.append(LogEntry(now_str, tag, message, detail))
        if len(self.logs) > 8:
            self.logs = self.logs[-8:]
        self.notify()

    def cycle_advisor_phase(self):
        phases = [
            ("before a plan", "reads the whole session, every\ntool call and result"),
            ("analyzing AST", "deep AST structure verification\nacross 14 files"),
            ("error repeats", "detected repeated exception,\nguiding fallback branch"),
            ("before done", "pre-flight checks passing,\nverifying unit tests"),
        ]
        curr_phase = self.advisor_state.active_phase
        curr_idx = 0
        for idx, (p_name, _) in enumerate(phases):
            if p_name == curr_phase:
                curr_idx = idx
                break
        next_idx = (curr_idx + 1) % len(phases)
        new_name, new_desc = phases[next_idx]
        self.advisor_state.active_phase = new_name
        self.advisor_state.active_desc = new_desc
        self.advisor_state.calls += 1
        self.add_log("fable", f"transitioned phase -> {new_name}")

    def trigger_mock_fork(self):
        self._sim_counter += 1
        base_forks = 1320 + self._sim_counter * 3
        self.fork_metrics.forks_count = f"{base_forks:,}"
        self.status_pills["jev"] = f"{base_forks:,} forks"
        self.refresh_live_state(notify=False)
        self.add_log("jev", "fork evaluation batch completed", f"total={base_forks}")
