from gravitui import (
    HORIZONTAL,
    LEFT,
    RIGHT,
    ROUNDED,
    Block,
    Buffer,
    Color,
    Fill,
    Layout,
    Length,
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


def render_prompt_bar(store, area: Rect, buf: Buffer) -> None:
    """Renders the bottom prompt line with blinking cursor and status capsules."""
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

    text_primary = Color.from_hex(ThemeColors.TEXT_PRIMARY)
    text_secondary = Color.from_hex(ThemeColors.TEXT_SECONDARY)
    text_white = Color.from_hex(ThemeColors.TEXT_WHITE)
    jev_accent = Color.from_hex(ThemeColors.JEV_ACCENT)
    opus_accent = Color.from_hex(ThemeColors.OPUS_ACCENT)
    sub_accent = Color.from_hex(ThemeColors.SUBAGENT_ACCENT)
    fable_accent = Color.from_hex(ThemeColors.FABLE_ACCENT)
    cursor_color = Color.from_hex(ThemeColors.CURSOR_COLOR)

    cur_char = "█" if store.cursor_visible else " "
    prompt_line = Line(
        [
            Span("❯ ", Style(fg=jev_accent, bg=bg, bold=True)),
            Span(f"{store.prompt_text} ", Style(fg=text_primary, bg=bg, bold=True)),
            Span(cur_char, Style(fg=cursor_color, bg=bg, bold=True)),
        ]
    )

    pills = store.status_pills
    pause_tag = "PAUSED" if store.paused else pills.get("fable", "advising")
    full_pills_line = Line(
        [
            Span("effort ", Style(fg=text_secondary, bg=bg, dim=True)),
            Span(f"[{pills.get('effort', 'high/medium')}] ", Style(fg=opus_accent, bg=bg, bold=True)),
            Span("sub ", Style(fg=text_secondary, bg=bg, dim=True)),
            Span(f"[{pills.get('subagents', '3/3')}] ", Style(fg=sub_accent, bg=bg, bold=True)),
            Span("fable ", Style(fg=text_secondary, bg=bg, dim=True)),
            Span(f"[{pause_tag}] ", Style(fg=fable_accent, bg=bg, bold=True)),
            Span("jev ", Style(fg=text_secondary, bg=bg, dim=True)),
            Span(f"[{pills.get('jev', '1,320 forks')}] ", Style(fg=jev_accent, bg=bg, bold=True)),
            Span("[Space/A/R/Q]", Style(fg=text_white, bg=bg, bold=True)),
        ]
    )

    compact_pills_line = Line(
        [
            Span(f"[{pause_tag}] ", Style(fg=fable_accent, bg=bg, bold=True)),
            Span("[Space:pause A:phase R:refresh Q:quit]", Style(fg=text_white, bg=bg, bold=True)),
        ]
    )

    if inner.width >= prompt_line.width + full_pills_line.width + 2:
        chosen_right = full_pills_line
    elif inner.width >= prompt_line.width + compact_pills_line.width + 2:
        chosen_right = compact_pills_line
    else:
        chosen_right = Line([Span("[Q:quit]", Style(fg=text_white, bg=bg, bold=True))])

    rw = min(inner.width, chosen_right.width)
    left_rect, right_rect = Layout.split(inner, HORIZONTAL, [Fill(1), Length(rw)])
    Paragraph([prompt_line], style=panel_style, align=LEFT, wrap=False).render(left_rect, buf)
    Paragraph([chosen_right], style=panel_style, align=RIGHT, wrap=False).render(right_rect, buf)
