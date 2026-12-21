"""Core parallel secret, PII/path, and repo-hygiene scanner."""

from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

IGNORE_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".svg",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".glb", ".gltf", ".fbx", ".blend", ".obj", ".stl",
    ".exe", ".dll", ".so", ".dylib", ".bin", ".pyd",
    ".zip", ".tar", ".gz", ".7z", ".rar",
    ".mp4", ".mkv", ".mov", ".mp3", ".wav", ".ogg", ".sf2",
    ".pdf", ".sqlite", ".db", ".pyc", ".pyo",
}

IGNORE_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next"
}

SENSITIVE_FILENAMES = [
    re.compile(r"(^|/)\.env(\.(?!example|sample|template).+)?$", re.I),
    re.compile(r"\.(pem|key|p12|pfx|jks|keystore)$", re.I),
    re.compile(r"(^|/)(id_rsa|id_ed25519|id_dsa|credentials\.json|secrets\.(?:json|ya?ml|toml|env|txt|ini|cfg)|\.pypirc|\.npmrc)$", re.I),
]

HYGIENE_FILENAMES = [
    re.compile(r"\.bak$", re.I),
    re.compile(r"(^|/)task\.md\.bak$", re.I),
]

SECRET_PATTERNS = [
    ("Private Key", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA |PGP )?PRIVATE KEY-----")),
    ("OpenAI/Anthropic Key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Google OAuth Secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}\b")),
    ("HuggingFace Token", re.compile(r"\bhf_[A-Za-z0-9]{34}(?![A-Za-z0-9])")),
    ("Hardcoded Secret", re.compile(
        r"(?i)\b(?:api_key|apikey|secret_key|client_secret|access_token|auth_token|private_key|password|passwd)\b\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']"
    )),
]

PII_PATTERNS = [
    ("Local User Path (Win)", re.compile(r"(?i)(?:[A-Za-z]:)?[\\/]+Users[\\/]+(?!Public\b|Default\b|All Users\b|<[^>]+>)([A-Za-z0-9._ -]{2,32})[\\/]")),
    ("Local User Path (Unix)", re.compile("(?:/" + "home/|/" + "Users/)([A-Za-z0-9._-]{2,32})/")),
]

PLACEHOLDER_HINTS = (
    "your_", "your-", "example", "placeholder", "changeme", "xxx", "dummy",
    "test", "fake", "<", "${", "{{", "sample", "alice", "bob", "user"
)


@dataclass
class Finding:
    category: str  # "SECRET" | "PII" | "HYGIENE"
    severity: str  # "CRIT" | "WARN" | "INFO"
    rule: str
    path: str
    line: int
    snippet: str
    source: str = "tree"  # "tree" | "history"


@dataclass
class RepoReport:
    name: str
    path: Path
    findings: list[Finding] = field(default_factory=list)
    files_scanned: int = 0
    error: str = ""

    @property
    def status(self) -> str:
        if self.error:
            return "ERR"
        if any(f.severity == "CRIT" for f in self.findings):
            return "CRIT"
        if any(f.severity == "WARN" for f in self.findings):
            return "WARN"
        return "CLEAN"

    def counts(self) -> tuple[int, int, int]:
        sec = sum(1 for f in self.findings if f.category == "SECRET")
        pii = sum(1 for f in self.findings if f.category == "PII")
        hyg = sum(1 for f in self.findings if f.category == "HYGIENE")
        return sec, pii, hyg


def mask_secret(val: str) -> str:
    if len(val) <= 8:
        return "***"
    return f"{val[:4]}...{val[-4:]}"


def is_test_path(rel_path: str) -> bool:
    low = rel_path.replace("\\", "/").lower()
    return (
        "/tests/" in f"/{low}"
        or "/test/" in f"/{low}"
        or "/__tests__/" in f"/{low}"
        or low.startswith(("tests/", "test/"))
        or ".test." in low
        or ".spec." in low
        or os.path.basename(low).startswith("test_")
    )


def discover_repos(root: Path, max_depth: int = 3) -> list[Path]:
    repos: list[Path] = []
    root = root.resolve()
    base_parts = len(root.parts)

    def walk(cur: Path) -> None:
        if len(cur.parts) - base_parts > max_depth:
            return
        try:
            entries = list(cur.iterdir())
        except OSError:
            return
        has_git = any(e.name == ".git" and e.is_dir() for e in entries)
        if has_git:
            repos.append(cur)
        for e in entries:
            if e.is_dir() and e.name not in IGNORE_DIRS and not e.name.startswith("."):
                walk(e)

    walk(root)
    return sorted(repos, key=lambda p: p.name.lower())


def _scan_text_lines(
    rel_path: str,
    text: str,
    source: str,
    extra_names: list[str],
) -> list[Finding]:
    out: list[Finding] = []
    test_file = is_test_path(rel_path)

    for line_no, line in enumerate(text.splitlines(), 1):
        if not test_file:
            for label, regex in SECRET_PATTERNS:
                m = regex.search(line)
                if not m:
                    continue
                val = m.group(1) if m.lastindex else m.group(0)
                low = val.lower()
                if any(h in low for h in PLACEHOLDER_HINTS):
                    continue
                if val.startswith(("os.environ", "os.getenv", "env.", "process.env")):
                    continue
                out.append(Finding("SECRET", "CRIT", label, rel_path, line_no, mask_secret(val), source))

        for label, regex in PII_PATTERNS:
            m = regex.search(line)
            if not m:
                continue
            user = m.group(1).strip().lower()
            if user in {"user", "username", "your-user", "example", "runner", "runneradmin", "app", "ubuntu", "vscode"}:
                continue
            out.append(Finding("PII", "WARN", label, rel_path, line_no, line.strip()[:100], source))

        for name in extra_names:
            if name and re.search(rf"(?i)\b{re.escape(name)}\b", line):
                out.append(Finding("PII", "WARN", f"Custom Term ({name})", rel_path, line_no, line.strip()[:100], source))

    return out


def scan_repo(
    repo: Path,
    include_history: bool = False,
    extra_names: list[str] | None = None,
    max_file_bytes: int = 1_000_000,
) -> RepoReport:
    report = RepoReport(name=repo.name, path=repo)
    names = extra_names or []

    # Hygiene: root files
    if not (repo / "README.md").exists():
        report.findings.append(Finding("HYGIENE", "INFO", "Missing README.md", "README.md", 0, "Repository root has no README.md"))
    if not any((repo / f).exists() for f in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        report.findings.append(Finding("HYGIENE", "INFO", "Missing LICENSE", "LICENSE", 0, "Repository root has no LICENSE file"))

    # Get tracked files via git ls-files (fallback to directory walk)
    try:
        res = subprocess.run(
            ["git", "-C", str(repo), "ls-files"],
            capture_output=True, text=True, timeout=10, check=True, encoding="utf-8", errors="replace"
        )
        rel_files = [f for f in res.stdout.splitlines() if f]
    except Exception:
        rel_files = []
        for p in repo.rglob("*"):
            if p.is_file() and not any(part in IGNORE_DIRS for part in p.parts):
                rel_files.append(str(p.relative_to(repo)).replace("\\", "/"))

    for rel in rel_files:
        norm = rel.replace("\\", "/")
        base = os.path.basename(norm)
        if base in {"LICENSE", "LICENSE.md", "CHANGELOG.md"}:
            continue

        for pat in SENSITIVE_FILENAMES:
            if pat.search(norm):
                report.findings.append(Finding("SECRET", "CRIT", "Sensitive Filename", norm, 0, norm))
                break

        for pat in HYGIENE_FILENAMES:
            if pat.search(norm):
                report.findings.append(Finding("HYGIENE", "WARN", "Leftover Backup File", norm, 0, norm))
                break

        if Path(norm).suffix.lower() in IGNORE_EXT:
            continue

        fpath = repo / norm
        try:
            if not fpath.is_file() or fpath.stat().st_size > max_file_bytes:
                continue
            raw = fpath.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue

        report.files_scanned += 1
        text = raw.decode("utf-8", errors="replace")
        report.findings.extend(_scan_text_lines(norm, text, "tree", names))

    if include_history:
        _scan_git_history(repo, report, names, max_file_bytes)

    return report


def _scan_git_history(
    repo: Path,
    report: RepoReport,
    extra_names: list[str],
    max_file_bytes: int,
) -> None:
    try:
        rev = subprocess.run(
            ["git", "-C", str(repo), "rev-list", "--all", "--objects"],
            capture_output=True, timeout=15, check=True
        )
    except Exception:
        return

    blobs: dict[str, str] = {}
    for line in rev.stdout.decode("utf-8", errors="replace").splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2:
            sha, path = parts
            if Path(path).suffix.lower() not in IGNORE_EXT:
                blobs.setdefault(sha, path)

    if not blobs or len(blobs) > 15000:
        if len(blobs) > 15000:
            report.findings.append(Finding("HYGIENE", "INFO", "History Skipped", ".git", 0, f"Skipped history ({len(blobs)} objects > 15000 cap)"))
        return

    stdin_bytes = ("\n".join(blobs.keys()) + "\n").encode("utf-8")
    try:
        batch = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "--batch"],
            input=stdin_bytes, capture_output=True, timeout=30
        )
    except Exception:
        return

    data = batch.stdout
    pos = 0
    total = len(data)
    while pos < total:
        nl = data.find(b"\n", pos)
        if nl == -1:
            break
        header = data[pos:nl].decode("utf-8", errors="replace").strip().split()
        pos = nl + 1
        if len(header) < 3 or header[1] == "missing":
            continue
        sha, obj_type, size = header[0], header[1], int(header[2])
        content = data[pos:pos + size]
        pos += size + 1  # skip trailing \n
        if obj_type != "blob" or size > max_file_bytes or b"\x00" in content[:4096]:
            continue
        rel = blobs.get(sha, "?")
        if os.path.basename(rel) in {"LICENSE", "CHANGELOG.md"}:
            continue
        text = content.decode("utf-8", errors="replace")
        for f in _scan_text_lines(rel, text, f"git:{sha[:7]}", extra_names):
            if f.category == "SECRET":
                report.findings.append(f)


def scan_all(
    root: Path,
    include_history: bool = False,
    extra_names: list[str] | None = None,
    workers: int = 8,
    on_progress: Callable[[int, int, RepoReport], None] | None = None,
) -> list[RepoReport]:
    repos = discover_repos(root)
    reports: list[RepoReport] = []
    total = len(repos)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(scan_repo, r, include_history, extra_names): r for r in repos}
        done = 0
        for fut in as_completed(futures):
            rep = fut.result()
            reports.append(rep)
            done += 1
            if on_progress:
                on_progress(done, total, rep)
    reports.sort(key=lambda r: ({"CRIT": 0, "WARN": 1, "ERR": 2, "CLEAN": 3}[r.status], r.name.lower()))
    return reports
