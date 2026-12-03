from gravitui import (
    LEFT,
    ROUNDED,
    Block,
    Buffer,
    Color,
    Line,
    Paragraph,
    Rect,
    Span,
    Style,
)

if __package__ and "." in __package__:
    from ..theme.colors import ThemeColors
else:
    from theme.colors import ThemeColors


def get_tag_color(tag: str) -> str:
    t = tag.lower()
    if "fable" in t:
        return ThemeColors.FABLE_ACCENT
    if "jev" in t:
        return ThemeColors.JEV_ACCENT
    if "opus" in t:
        return ThemeColors.OPUS_ACCENT
    return ThemeColors.SUBAGENT_ACCENT


def render_session_logs(logs, area: Rect, buf: Buffer) -> None:
    """Renders the terminal session log panel into a GraviTUI Buffer."""
    if area.is_empty():
        return

    bg = Color.from_hex(ThemeColors.LOG_BG)
    border = Color.from_hex(ThemeColors.LOG_BORDER)
    text_primary = Color.from_hex(ThemeColors.TEXT_PRIMARY)
    text_secondary = Color.from_hex(ThemeColors.TEXT_SECONDARY)
    text_muted = Color.from_hex(ThemeColors.TEXT_MUTED)
    meta_fg = Color.from_hex(ThemeColors.JEV_ACCENT)

    panel_style = Style(bg=bg)
    block = Block(
        borders=ROUNDED,
        title="session log",
        title_align=LEFT,
        border_style=Style(fg=border),
        title_style=Style(fg=text_secondary, bold=True),
        style=panel_style,
    )
    block.render(area, buf)

    inner = block.inner(area).pad(1, 0, 1, 0)
    if inner.is_empty():
        return

    display_logs = logs[-inner.height :] if logs else []
    lines = []
    for entry in display_logs:
        source_name = getattr(entry, "source", getattr(entry, "tag", "system"))
        meta_info = getattr(entry, "meta", getattr(entry, "detail", ""))
        tag_color = Color.from_hex(get_tag_color(source_name))

        spans = [
            Span(f"{entry.time}  ", Style(fg=text_muted, bg=bg, dim=True)),
            Span(f"[{source_name:<10}] ", Style(fg=tag_color, bg=bg, bold=True)),
        ]
        if meta_info:
            spans.append(Span(f"{entry.message:<44} ", Style(fg=text_primary, bg=bg)))
            spans.append(Span(f"({meta_info})", Style(fg=meta_fg, bg=bg, dim=True)))
        else:
            spans.append(Span(entry.message, Style(fg=text_primary, bg=bg)))
        lines.append(Line(spans))

    Paragraph(lines, style=panel_style, align=LEFT, wrap=False).render(inner, buf)
