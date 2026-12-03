from typing import List

from gravitui import (
    CENTER,
    HORIZONTAL,
    LEFT,
    RIGHT,
    ROUNDED,
    VERTICAL,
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


def _draw_top_bus(buf: Buffer, area: Rect, centers: List[int], mid_x: int, flow_st: Style, muted_st: Style) -> None:
    if area.is_empty() or not centers:
        return
    y = area.y
    if area.height >= 3:
        label = "delegate to subagents · effort medium"
        lx = area.x + max(0, (area.width - len(label)) // 2)
        buf.put_str(lx, y, label[: area.width], muted_st, clip=area)
        y += 1
    if area.height >= 2 and y < area.bottom:
        left_cx, right_cx = centers[0], centers[-1]
        for x in range(left_cx, right_cx + 1):
            if x == left_cx and x == right_cx:
                ch = "│"
            elif x == left_cx:
                ch = "┌"
            elif x == right_cx:
                ch = "┐"
            elif x in centers and x == mid_x:
                ch = "┼"
            elif x == mid_x:
                ch = "┴"
            elif x in centers:
                ch = "┬"
            else:
                ch = "─"
            buf.set_char(x, y, ch, flow_st, clip=area)
        y += 1
    if y < area.bottom:
        for cx in centers:
            buf.set_char(cx, y, "▼", flow_st, clip=area)


def _draw_bottom_bus(buf: Buffer, area: Rect, centers: List[int], mid_x: int, flow_st: Style) -> None:
    if area.is_empty() or not centers:
        return
    y = area.y
    if area.height >= 3:
        for cx in centers:
            buf.set_char(cx, y, "▲", flow_st, clip=area)
        y += 1
    if area.height >= 2 and y < area.bottom:
        left_cx, right_cx = centers[0], centers[-1]
        for x in range(left_cx, right_cx + 1):
            if x == left_cx and x == right_cx:
                ch = "│"
            elif x == left_cx:
                ch = "└"
            elif x == right_cx:
                ch = "┘"
            elif x in centers and x == mid_x:
                ch = "┼"
            elif x == mid_x:
                ch = "┬"
            elif x in centers:
                ch = "┴"
            else:
                ch = "─"
            buf.set_char(x, y, ch, flow_st, clip=area)
        y += 1
    if y < area.bottom:
        buf.set_char(mid_x, y, "▼", flow_st, clip=area)


def render_flow_tree(store, area: Rect, buf: Buffer) -> None:
    """Renders the hierarchical Agent Tree flow layout into a GraviTUI Buffer."""
    if area.is_empty():
        return

    canvas_bg = Color.from_hex(ThemeColors.BG_CANVAS)
    buf.fill(area, " ", Style(bg=canvas_bg))

    text_primary = Color.from_hex(ThemeColors.TEXT_PRIMARY)
    text_secondary = Color.from_hex(ThemeColors.TEXT_SECONDARY)
    flow_color = Color.from_hex(ThemeColors.LINE_FLOW)

    opus_accent = Color.from_hex(ThemeColors.OPUS_ACCENT)
    opus_border = Color.from_hex(ThemeColors.OPUS_BORDER)
    opus_bg = Color.from_hex(ThemeColors.OPUS_BG)

    jev_accent = Color.from_hex(ThemeColors.JEV_ACCENT)
    jev_border = Color.from_hex(ThemeColors.JEV_BORDER)
    jev_bg = Color.from_hex(ThemeColors.JEV_BG)
    jev_fill = Color.from_hex(ThemeColors.JEV_BAR_FILL)

    sub_accent = Color.from_hex(ThemeColors.SUBAGENT_ACCENT)
    sub_border = Color.from_hex(ThemeColors.SUBAGENT_BORDER)
    sub_bg = Color.from_hex(ThemeColors.SUBAGENT_BG)

    flow_st = Style(fg=flow_color, bg=canvas_bg, bold=True)
    muted_st = Style(fg=text_secondary, bg=canvas_bg, dim=True)

    h = area.height
    if h >= 24:
        rem = h - (3 + 7 + 6 + 3)
        c1_h = 2 if rem >= 7 else 1
        c2_h = 3 if rem >= 6 else 2
        c3_h = 3 if rem >= 8 else 2
        constraints = [
            Length(3),
            Length(c1_h),
            Length(7),
            Length(c2_h),
            Length(6),
            Length(c3_h),
            Length(3),
        ]
    else:
        constraints = [
            Length(3 if h >= 9 else h),
            Length(1 if h >= 20 else 0),
            Fill(3),
            Length(1 if h >= 18 else 0),
            Fill(3),
            Length(1 if h >= 19 else 0),
            Length(3 if h >= 15 else 0),
        ]

    top_rect, c1_rect, jev_rect, c2_rect, sub_rect, c3_rect, ret_rect = Layout.split(
        area, VERTICAL, constraints
    )

    # 1. Top Card: Host / Main Session
    agent = store.agent_state
    if not top_rect.is_empty():
        opus_style = Style(bg=opus_bg)
        opus_block = Block(
            borders=ROUNDED,
            border_style=Style(fg=opus_border),
            style=opus_style,
        )
        opus_block.render(top_rect, buf)
        top_inner = opus_block.inner(top_rect)
        if not top_inner.is_empty():
            title_part = f"{agent.model_name} · {agent.session_title}"
            eff_part = f"{'▮' * agent.effort_blocks} {agent.effort_level}"
            ctx_part = f"ctx: {agent.context_window}"
            status_color = sub_accent if agent.status.upper() == "ONLINE" else opus_accent

            full_len = len(title_part) + 5 + len(agent.role_description) + 5 + len(eff_part) + 5 + len(ctx_part)
            role_text = agent.role_description if full_len <= top_inner.width else agent.status

            spans = [
                Span(title_part, Style(fg=opus_accent, bg=opus_bg, bold=True)),
                Span("  │  ", Style(fg=flow_color, bg=opus_bg)),
                Span(role_text, Style(fg=status_color, bg=opus_bg, bold=True)),
            ]
            if top_inner.width >= 60:
                spans.extend(
                    [
                        Span("  │  ", Style(fg=flow_color, bg=opus_bg)),
                        Span("effort ", Style(fg=text_secondary, bg=opus_bg)),
                        Span("▮" * agent.effort_blocks, Style(fg=opus_accent, bg=opus_bg, bold=True)),
                        Span(f" {agent.effort_level}", Style(fg=text_secondary, bg=opus_bg)),
                    ]
                )
            if top_inner.width >= 76:
                spans.extend(
                    [
                        Span("  │  ", Style(fg=flow_color, bg=opus_bg)),
                        Span(ctx_part, Style(fg=text_primary, bg=opus_bg, bold=True)),
                    ]
                )
            Paragraph([Line(spans)], style=opus_style, align=CENTER, wrap=False).render(top_inner, buf)

    # Connector 1
    subagents = store.subagents
    sub_rects = (
        Layout.split(sub_rect, HORIZONTAL, [Fill(1)] * len(subagents), spacing=1)
        if subagents and not sub_rect.is_empty()
        else []
    )
    centers = [r.x + r.width // 2 for r in sub_rects]
    if len(centers) % 2 == 1 and centers:
        mid_x = centers[len(centers) // 2]
    else:
        mid_x = area.x + area.width // 2

    if not c1_rect.is_empty():
        if c1_rect.height >= 2:
            buf.set_char(mid_x, c1_rect.y, "│", flow_st, clip=c1_rect)
            buf.set_char(mid_x, c1_rect.y + 1, "▼", flow_st, clip=c1_rect)
        else:
            buf.set_char(mid_x, c1_rect.y, "▼", flow_st, clip=c1_rect)

    # 2. Middle Card: JEV · fork layer
    if not jev_rect.is_empty():
        fm = store.fork_metrics
        jev_style = Style(bg=jev_bg)
        jev_block = Block(
            borders=ROUNDED,
            border_style=Style(fg=jev_border),
            style=jev_style,
        )
        jev_block.render(jev_rect, buf)
        jev_inner = jev_block.inner(jev_rect).pad(1, 0, 1, 0)
        if not jev_inner.is_empty():
            left_hdr = Line([Span(fm.layer_name, Style(fg=jev_accent, bg=jev_bg, bold=True))])
            right_hdr = Line(
                [
                    Span("forks ", Style(fg=text_secondary, bg=jev_bg, dim=True)),
                    Span(fm.forks_count, Style(fg=jev_accent, bg=jev_bg, bold=True)),
                ]
            )
            rw = min(jev_inner.width, right_hdr.width)
            hdr_area = Rect(jev_inner.x, jev_inner.y, jev_inner.width, 1)
            l_rect, r_rect = Layout.split(hdr_area, HORIZONTAL, [Fill(1), Length(rw)])
            Paragraph([left_hdr], style=jev_style, align=LEFT, wrap=False).render(l_rect, buf)
            Paragraph([right_hdr], style=jev_style, align=RIGHT, wrap=False).render(r_rect, buf)

            bar_w = 14 if jev_inner.width >= 48 else 8
            max_meters = max(0, jev_inner.height - (2 if jev_inner.height >= 3 else 1))
            for idx, meter in enumerate(fm.meters[:max_meters]):
                row_rect = Rect(jev_inner.x, jev_inner.y + 1 + idx, jev_inner.width, 1)
                filled = max(0, min(bar_w, int(round(meter.value * bar_w))))
                empty = bar_w - filled
                pct = f"{int(round(meter.value * 100)):>3}%"
                m_line = Line(
                    [
                        Span(f"{meter.label:<14} ", Style(fg=text_primary, bg=jev_bg)),
                        Span("[", Style(fg=text_secondary, bg=jev_bg)),
                        Span("█" * filled, Style(fg=jev_fill, bg=jev_bg)),
                        Span("░" * empty, Style(fg=jev_border, bg=jev_bg)),
                        Span("] ", Style(fg=text_secondary, bg=jev_bg)),
                        Span(f"{pct} ", Style(fg=text_primary, bg=jev_bg, bold=True)),
                        Span(meter.tag, Style(fg=sub_accent, bg=jev_bg)),
                    ]
                )
                Paragraph([m_line], style=jev_style, align=LEFT, wrap=False).render(row_rect, buf)

            if jev_inner.height >= 3:
                foot_rect = Rect(jev_inner.x, jev_inner.bottom - 1, jev_inner.width, 1)
                foot_line = Line(
                    [Span(fm.footnote, Style(fg=text_secondary, bg=jev_bg, italic=True, dim=True))]
                )
                Paragraph([foot_line], style=jev_style, align=LEFT, wrap=False).render(foot_rect, buf)

    # 3. Subagent Cards + Connectors 2 & 3
    _draw_top_bus(buf, c2_rect, centers, mid_x, flow_st, muted_st)

    pulse_frames = ["◎", "◉", "●", "○"]
    pulse_char = "⏸" if store.paused else pulse_frames[store.pulse_phase % len(pulse_frames)]

    for sub, s_rect in zip(subagents, sub_rects):
        if s_rect.is_empty():
            continue
        s_style = Style(bg=sub_bg)
        s_block = Block(
            borders=ROUNDED,
            border_style=Style(fg=sub_border),
            style=s_style,
        )
        status_fg = sub_accent if sub.status == "running" else opus_accent
        lines = [
            Line([Span(sub.name, Style(fg=sub_accent, bg=sub_bg, bold=True))]),
            Line(
                [
                    Span(
                        f"{sub.model} │ {'▮' * sub.effort_blocks} {sub.effort_level}",
                        Style(fg=text_primary, bg=sub_bg),
                    )
                ]
            ),
            Line([Span(sub.role_description, Style(fg=text_secondary, bg=sub_bg, dim=True))]),
            Line([Span(f"{pulse_char} {sub.status}", Style(fg=status_fg, bg=sub_bg, bold=True))]),
        ]
        Paragraph(lines, style=s_style, align=CENTER, wrap=False, block=s_block).render(s_rect, buf)

    _draw_bottom_bus(buf, c3_rect, centers, mid_x, flow_st)

    # 4. Bottom Return Card
    if not ret_rect.is_empty():
        ret_style = Style(bg=opus_bg)
        ret_block = Block(
            borders=ROUNDED,
            border_style=Style(fg=opus_border),
            style=ret_style,
        )
        ret_line = Line(
            [
                Span(agent.return_title, Style(fg=opus_accent, bg=opus_bg, bold=True)),
                Span("  │  ", Style(fg=flow_color, bg=opus_bg)),
                Span(agent.return_action, Style(fg=text_primary, bg=opus_bg)),
            ]
        )
        Paragraph([ret_line], style=ret_style, align=CENTER, wrap=False, block=ret_block).render(
            ret_rect, buf
        )
