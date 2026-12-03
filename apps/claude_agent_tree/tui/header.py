from gravitui import (
    ROUNDED,
    Block,
    Buffer,
    Color,
    Fill,
    HORIZONTAL,
    LEFT,
    Layout,
    Length,
    Line,
    Paragraph,
    RIGHT,
    Rect,
    Span,
    Style,
)

if __package__ and "." in __package__:
    from ..theme.colors import ThemeColors
else:
    from theme.colors import ThemeColors


def render_header(store, area: Rect, buf: Buffer) -> None:
    """Renders the top application header with title, status tags, and legend."""
    if area.is_empty():
        return

    bg = Color.from_hex(ThemeColors.BG_PANEL)
    panel_style = Style(bg=bg)
    block = Block(
        borders=ROUNDED,
        border_style=Style(fg=Color.from_hex(ThemeColors.LINE_FLOW)),
        style=panel_style,
    )
    block.render(area, buf)

    inner = block.inner(area).pad(1, 0, 1, 0)
    if inner.is_empty():
        return

    left_line = Line(
        [
            Span("◈ ", Style(fg=Color.from_hex(ThemeColors.JEV_ACCENT), bg=bg, bold=True)),
            Span(
                "CLAUDE CODE AGENT TREE",
                Style(fg=Color.from_hex(ThemeColors.TEXT_PRIMARY), bg=bg, bold=True),
            ),
            Span(
                "  [GraviTUI]",
                Style(fg=Color.from_hex(ThemeColors.TEXT_SECONDARY), bg=bg, dim=True),
            ),
        ]
    )

    agent = store.agent_state
    host_badge = f"[{agent.model_name.upper()} · {agent.status}] "

    full_right = Line(
        [
            Span("● opus ", Style(fg=Color.from_hex(ThemeColors.OPUS_ACCENT), bg=bg)),
            Span("● sub ", Style(fg=Color.from_hex(ThemeColors.SUBAGENT_ACCENT), bg=bg)),
            Span("● jev ", Style(fg=Color.from_hex(ThemeColors.JEV_ACCENT), bg=bg)),
            Span("● fable ", Style(fg=Color.from_hex(ThemeColors.FABLE_ACCENT), bg=bg)),
            Span("│ ", Style(fg=Color.from_hex(ThemeColors.LINE_FLOW), bg=bg)),
            Span(host_badge, Style(fg=Color.from_hex(ThemeColors.OPUS_ACCENT), bg=bg, bold=True)),
            Span("◆ [FABLE 5.1]", Style(fg=Color.from_hex(ThemeColors.FABLE_ACCENT), bg=bg, bold=True)),
        ]
    )
    compact_right = Line(
        [
            Span(host_badge, Style(fg=Color.from_hex(ThemeColors.OPUS_ACCENT), bg=bg, bold=True)),
            Span("◆ [FABLE 5.1]", Style(fg=Color.from_hex(ThemeColors.FABLE_ACCENT), bg=bg, bold=True)),
        ]
    )

    if inner.width >= left_line.width + full_right.width + 2:
        right_line = full_right
    else:
        right_line = compact_right

    right_w = min(inner.width, right_line.width)
    if inner.width >= left_line.width + right_w + 1:
        left_rect, right_rect = Layout.split(inner, HORIZONTAL, [Fill(1), Length(right_w)])
        Paragraph([left_line], style=panel_style, align=LEFT, wrap=False).render(left_rect, buf)
        Paragraph([right_line], style=panel_style, align=RIGHT, wrap=False).render(right_rect, buf)
    else:
        Paragraph([left_line], style=panel_style, align=LEFT, wrap=False).render(inner, buf)
