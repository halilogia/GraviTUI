"""Fast parallel disk scanner and junk folder detector (excluding build outputs)."""

from __future__ import annotations

import os
import stat
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

BYTES_PER_GB = 1024 ** 3
BYTES_PER_MB = 1024 ** 2
_FILE_ATTRIBUTE_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)

# Build artifact folders (dist, build, target, bin, obj, .next, .nuxt, .godot, out)
# are intentionally excluded so you never lose compiled builds.
JUNK_FOLDER_CATEGORIES: dict[str, str] = {
    "node_modules": "Node.js Bağımlılıkları",
    ".venv": "Python Sanal Ortam",
    "venv": "Python Sanal Ortam",
    "__pycache__": "Python Önbellek",
    ".pytest_cache": "Pytest Önbellek",
    ".mypy_cache": "Mypy Önbellek",
    ".ruff_cache": "Ruff Önbellek",
    ".tox": "Python Test Ortamı",
    ".nox": "Python Test Ortamı",
    ".hypothesis": "Hypothesis Önbellek",
    ".turbo": "Turborepo Önbellek",
    ".vite": "Vite Önbellek",
    ".parcel-cache": "Parcel Önbellek",
    ".swc": "SWC Önbellek",
    ".docusaurus": "Docusaurus Önbellek",
    ".cache": "Araç Önbelleği",
}


def format_gb(size_bytes: int) -> str:
    """Format byte count in GB with adaptive precision."""
    gb = size_bytes / BYTES_PER_GB
    if gb >= 10.0:
        return f"{gb:,.2f} GB"
    if gb >= 0.1:
        return f"{gb:,.3f} GB"
    mb = size_bytes / BYTES_PER_MB
    if mb >= 1.0:
        return f"{mb:,.1f} MB ({gb:.3f} GB)"
    return f"{size_bytes / 1024:,.0f} KB ({gb:.4f} GB)"


def format_gb_short(size_bytes: int) -> str:
    """Compact GB string for table columns."""
    gb = size_bytes / BYTES_PER_GB
    if gb >= 1.0:
        return f"{gb:,.2f} GB"
    if gb >= 0.01:
        return f"{gb:,.3f} GB"
    mb = size_bytes / BYTES_PER_MB
    if mb >= 0.1:
        return f"{mb:,.1f} MB"
    return f"{size_bytes / 1024:,.0f} KB"


@dataclass
class FolderNode:
    """Represents a directory in the scanned tree."""

    name: str
    path: Path
    size_bytes: int = 0
    file_count: int = 0
    children: dict[str, "FolderNode"] = field(default_factory=dict)
    parent: "FolderNode | None" = field(default=None, repr=False)
    is_junk: bool = False
    junk_category: str = ""

    @property
    def size_gb(self) -> float:
        return self.size_bytes / BYTES_PER_GB

    def sorted_children(self) -> list["FolderNode"]:
        return sorted(self.children.values(), key=lambda n: n.size_bytes, reverse=True)

    def remove_from_tree(self) -> None:
        """Detach this node and subtract its size/files from all ancestors."""
        delta_bytes = self.size_bytes
        delta_files = self.file_count
        parent = self.parent
        if parent is not None:
            parent.children.pop(self.name, None)
        while parent is not None:
            parent.size_bytes = max(0, parent.size_bytes - delta_bytes)
            parent.file_count = max(0, parent.file_count - delta_files)
            parent = parent.parent
        self.parent = None


@dataclass
class JunkEntry:
    """Represents a cleanable/junk folder detected during scan."""

    name: str
    category: str
    path: Path
    size_bytes: int
    file_count: int
    node: FolderNode

    @property
    def size_gb(self) -> float:
        return self.size_bytes / BYTES_PER_GB


@dataclass
class ScanResult:
    """Complete result of scanning a root directory."""

    root: FolderNode
    junk_entries: list[JunkEntry]
    all_folders: list[FolderNode]
    errors: list[str] = field(default_factory=list)
    cancelled: bool = False
    duration_seconds: float = 0.0
    skipped_reparse_points: int = 0


def _detect_junk_category(dir_name: str) -> str:
    """Return junk category name if dir_name is a known junk/cache folder."""
    return JUNK_FOLDER_CATEGORIES.get(dir_name, "")


def _has_reparse_attribute(entry: os.DirEntry[str]) -> bool:
    """Return True if entry carries the Windows FILE_ATTRIBUTE_REPARSE_POINT flag."""
    if not _FILE_ATTRIBUTE_REPARSE_POINT:
        return False
    st = entry.stat(follow_symlinks=False)
    return bool(getattr(st, "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT)


def _read_dir_entries(
    path: Path,
    errors_out: list[str],
    cancel_event: threading.Event | None = None,
) -> tuple[list[os.DirEntry[str]], int, int, int]:
    """Read immediate subdirs and file totals, skipping symlinks and reparse points."""
    subdirs: list[os.DirEntry[str]] = []
    local_bytes = 0
    local_files = 0
    skipped_reparse = 0

    with os.scandir(path) as it:
        for entry in it:
            if cancel_event is not None and cancel_event.is_set():
                break
            try:
                if entry.is_symlink():
                    skipped_reparse += 1
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if _has_reparse_attribute(entry):
                        skipped_reparse += 1
                        continue
                    subdirs.append(entry)
                elif entry.is_file(follow_symlinks=False):
                    local_files += 1
                    local_bytes += entry.stat(follow_symlinks=False).st_size
            except OSError as exc:
                errors_out.append(f"{entry.path}: {exc}")

    return subdirs, local_bytes, local_files, skipped_reparse


def _scan_subtree(
    path: Path,
    parent: FolderNode | None,
    inside_junk: bool,
    junk_out: list[JunkEntry],
    all_nodes_out: list[FolderNode],
    errors_out: list[str],
    cancel_event: threading.Event | None,
    on_progress: Callable[[int, int, str], None] | None,
    progress_state: list[int],
    progress_lock: threading.Lock,
    is_junk_root: bool = False,
    skipped_reparse_out: list[int] | None = None,
) -> FolderNode:
    node = FolderNode(name=path.name or str(path), path=path, parent=parent)
    if parent is not None and not inside_junk:
        all_nodes_out.append(node)

    if cancel_event is not None and cancel_event.is_set():
        return node

    subdirs: list[os.DirEntry[str]] = []
    local_bytes = 0
    local_files = 0

    try:
        subdirs, local_bytes, local_files, skipped_here = _read_dir_entries(
            path, errors_out, cancel_event
        )
        if skipped_reparse_out is not None and skipped_here:
            skipped_reparse_out[0] += skipped_here
    except OSError as exc:
        errors_out.append(f"{path}: {exc}")

    if on_progress is not None:
        with progress_lock:
            progress_state[0] += 1
            progress_state[1] += local_bytes
            dirs_count, total_bytes = progress_state[0], progress_state[1]
        if dirs_count % 50 == 0:
            on_progress(dirs_count, total_bytes, str(path))

    child_inside_junk = inside_junk or is_junk_root
    for sub in subdirs:
        if cancel_event is not None and cancel_event.is_set():
            break
        junk_cat = "" if child_inside_junk else _detect_junk_category(sub.name)
        child_node = _scan_subtree(
            Path(sub.path),
            node,
            child_inside_junk,
            junk_out,
            all_nodes_out,
            errors_out,
            cancel_event,
            on_progress,
            progress_state,
            progress_lock,
            is_junk_root=bool(junk_cat),
            skipped_reparse_out=skipped_reparse_out,
        )
        if junk_cat:
            child_node.is_junk = True
            child_node.junk_category = junk_cat
            junk_out.append(
                JunkEntry(
                    name=child_node.name,
                    category=junk_cat,
                    path=child_node.path,
                    size_bytes=child_node.size_bytes,
                    file_count=child_node.file_count,
                    node=child_node,
                )
            )
        node.children[child_node.name] = child_node
        local_bytes += child_node.size_bytes
        local_files += child_node.file_count

    node.size_bytes = local_bytes
    node.file_count = local_files
    return node


def scan_directory(
    root_path: Path,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int, str], None] | None = None,
) -> ScanResult:
    """Scan root_path in parallel across top-level subdirectories."""
    t0 = time.perf_counter()
    root_path = root_path.resolve()
    root_node = FolderNode(name=root_path.name or str(root_path), path=root_path)
    junk_entries: list[JunkEntry] = []
    all_nodes: list[FolderNode] = []
    errors: list[str] = []
    progress_state = [0, 0]
    progress_lock = threading.Lock()
    skipped_reparse_points = 0

    try:
        top_subdirs, root_bytes, root_files, top_skipped = _read_dir_entries(
            root_path, errors, cancel_event
        )
        skipped_reparse_points += top_skipped
    except OSError as exc:
        errors.append(f"{root_path}: {exc}")
        return ScanResult(
            root=root_node,
            junk_entries=[],
            all_folders=[],
            errors=errors,
            duration_seconds=time.perf_counter() - t0,
            skipped_reparse_points=skipped_reparse_points,
        )

    max_workers = min(8, max(1, len(top_subdirs)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for sub in top_subdirs:
            local_junk: list[JunkEntry] = []
            local_nodes: list[FolderNode] = []
            local_errors: list[str] = []
            local_skipped = [0]
            junk_cat = _detect_junk_category(sub.name)
            fut = executor.submit(
                _scan_subtree,
                Path(sub.path),
                root_node,
                False,
                local_junk,
                local_nodes,
                local_errors,
                cancel_event,
                on_progress,
                progress_state,
                progress_lock,
                bool(junk_cat),
                local_skipped,
            )
            futures[fut] = (junk_cat, local_junk, local_nodes, local_errors, local_skipped)

        for fut in as_completed(futures):
            junk_cat, local_junk, local_nodes, local_errors, local_skipped = futures[fut]
            child_node = fut.result()
            if junk_cat:
                child_node.is_junk = True
                child_node.junk_category = junk_cat
                local_junk.append(
                    JunkEntry(
                        name=child_node.name,
                        category=junk_cat,
                        path=child_node.path,
                        size_bytes=child_node.size_bytes,
                        file_count=child_node.file_count,
                        node=child_node,
                    )
                )
            root_node.children[child_node.name] = child_node
            root_bytes += child_node.size_bytes
            root_files += child_node.file_count
            junk_entries.extend(local_junk)
            all_nodes.extend(local_nodes)
            errors.extend(local_errors)
            skipped_reparse_points += local_skipped[0]

    root_node.size_bytes = root_bytes
    root_node.file_count = root_files

    junk_entries.sort(key=lambda j: j.size_bytes, reverse=True)
    all_nodes.sort(key=lambda n: n.size_bytes, reverse=True)

    return ScanResult(
        root=root_node,
        junk_entries=junk_entries,
        all_folders=all_nodes,
        errors=errors,
        cancelled=bool(cancel_event and cancel_event.is_set()),
        duration_seconds=time.perf_counter() - t0,
        skipped_reparse_points=skipped_reparse_points,
    )
