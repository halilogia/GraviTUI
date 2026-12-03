from gravitui import (
    Buffer,
    Color,
    Fill,
    HORIZONTAL,
    Layout,
    Length,
    Style,
    VERTICAL,
)

from .advisor_view import render_advisor
from .flow_view import render_flow_tree
from .header import render_header
from .log_view import render_session_logs
from .prompt_view import render_prompt_bar

if __package__ and "." in __package__:
    from ..theme.colors import ThemeColors
else:
    from theme.colors import ThemeColors


def render_dashboard(store, buf: Buffer) -> None:
    """Renders the complete Claude Code Agent Tree dashboard into a GraviTUI Buffer."""
    area = buf.area
    if area.is_empty():
        return

    buf.fill(area, " ", Style(bg=Color.from_hex(ThemeColors.BG_CANVAS)))

    w, h = buf.width, buf.height
    header_h = 3 if h >= 12 else 0
    footer_h = 3 if h >= 12 else 0
    if h >= 40:
        logs_h = 10
    elif h >= 38:
        logs_h = 8
    elif h >= 32:
        logs_h = 6
    elif h >= 20:
        logs_h = 5
    else:
        logs_h = 0

    header_rect, main_rect, logs_rect, footer_rect = Layout.split(
        area,
        VERTICAL,
        [Length(header_h), Fill(1), Length(logs_h), Length(footer_h)],
    )

    advisor_w = 30 if w >= 100 else (26 if w >= 72 else 0)
    advisor_rect, tree_rect = Layout.split(
        main_rect,
        HORIZONTAL,
        [Length(advisor_w), Fill(1)],
    )

    render_header(store, header_rect, buf)
    render_advisor(store.advisor_state, advisor_rect, buf)
    render_flow_tree(store, tree_rect, buf)
    render_session_logs(store.logs, logs_rect, buf)
    render_prompt_bar(store, footer_rect, buf)


def build_dashboard_layout(store, console_width: int = 120, console_height: int = 38) -> Buffer:
    """Renders the dashboard into a fresh Buffer (backward-compatible entrypoint)."""
    buf = Buffer(max(0, console_width), max(0, console_height))
    render_dashboard(store, buf)
    return buf
