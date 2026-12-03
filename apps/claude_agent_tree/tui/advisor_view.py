from gravitui import (
    ROUNDED,
    Block,
    Buffer,
    Color,
    Fill,
    LEFT,
    Layout,
    Length,
    Line,
    Paragraph,
    Rect,
    Span,
    Style,
    VERTICAL,
)

if __package__ and "." in __package__:
    from ..theme.colors import ThemeColors
else:
    from theme.colors import ThemeColors


def render_advisor(advisor_state, area: Rect, buf: Buffer) -> None:
    """Renders the left column FABLE 5.1 Advisor card into a GraviTUI Buffer."""
    if area.is_empty():
        return

    advisor = getattr(advisor_state, "advisor_state", advisor_state)

    bg = Color.from_hex(ThemeColors.FABLE_BG)
    badge_bg = Color.from_hex(ThemeColors.FABLE_BADGE_BG)
    accent = Color.from_hex(ThemeColors.FABLE_ACCENT)
    border = Color.from_hex(ThemeColors.FABLE_BORDER)
    text_primary = Color.from_hex(ThemeColors.TEXT_PRIMARY)
    text_secondary = Color.from_hex(ThemeColors.TEXT_SECONDARY)
    text_muted = Color.from_hex(ThemeColors.TEXT_MUTED)
    text_bright = Color.from_hex(ThemeColors.FABLE_TEXT_BRIGHT)

    panel_style = Style(bg=bg)
    block = Block(
        borders=ROUNDED,
        title="Advisor",
        title_align=LEFT,
        border_style=Style(fg=border),
        title_style=Style(fg=accent, bold=True),
        style=panel_style,
    )
    block.render(area, buf)

    inner = block.inner(area).pad(1, 0, 1, 0)
    if inner.is_empty():
        return

    hdr_h = 2 if inner.height >= 6 else 1
    badge_h = 3 if inner.height >= 8 else 0
    hdr_rect, badge_rect, body_rect = Layout.split(
        inner, VERTICAL, [Length(hdr_h), Length(badge_h), Fill(1)]
    )

    hdr_lines = [
        Line([Span(advisor.name, Style(fg=accent, bg=bg, bold=True))]),
        Line([Span(advisor.subtitle, Style(fg=text_secondary, bg=bg, dim=True))]),
    ]
    Paragraph(hdr_lines, style=panel_style, align=LEFT, wrap=False).render(hdr_rect, buf)

    if not badge_rect.is_empty():
        badge_style = Style(bg=badge_bg)
        badge_block = Block(
            borders=ROUNDED,
            border_style=Style(fg=accent),
            style=badge_style,
        )
        badge_line = Line(
            [Span(f"◆ {advisor.active_phase}", Style(fg=text_bright, bg=badge_bg, bold=True))]
        )
        Paragraph([badge_line], style=badge_style, align=LEFT, wrap=False, block=badge_block).render(
            badge_rect, buf
        )

    if body_rect.is_empty():
        return

    spacious = body_rect.height >= 19
    body_lines = []
    for desc_ln in advisor.active_desc.split("\n"):
        body_lines.append(Line([Span(desc_ln, Style(fg=text_secondary, bg=bg))]))
    if spacious:
        body_lines.append(Line([]))

    body_lines.append(Line([Span(advisor.advice_header, Style(fg=text_secondary, bg=bg, dim=True))]))
    for adv in advisor.last_advice:
        body_lines.append(Line([Span(f"• {adv}", Style(fg=text_primary, bg=bg, bold=True))]))
    if spacious:
        body_lines.append(Line([]))

    body_lines.append(
        Line(
            [
                Span("calls: ", Style(fg=text_secondary, bg=bg)),
                Span(f"{advisor.calls}  ", Style(fg=text_primary, bg=bg, bold=True)),
                Span("tokens: ", Style(fg=text_secondary, bg=bg)),
                Span(advisor.tokens_read, Style(fg=accent, bg=bg, bold=True)),
            ]
        )
    )
    if body_rect.height >= 20:
        body_lines.append(Line([]))

    for note_ln in advisor.routine_note.split("\n"):
        body_lines.append(Line([Span(note_ln, Style(fg=text_muted, bg=bg, italic=True))]))
    body_lines.append(Line([Span(f"◇ {advisor.error_phase}", Style(fg=text_secondary, bg=bg))]))
    for rule_ln in advisor.advice_rule.split("\n"):
        body_lines.append(Line([Span(rule_ln, Style(fg=text_muted, bg=bg, italic=True))]))
    body_lines.append(Line([Span(f"◇ {advisor.final_phase}", Style(fg=text_secondary, bg=bg))]))

    Paragraph(body_lines, style=panel_style, align=LEFT, wrap=True).render(body_rect, buf)
