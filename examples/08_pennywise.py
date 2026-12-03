"""Pennywise Kabus Portresi: Korkunç prosedürel karakter matrisi ve Deadlights.

Kontroller:
  [Space] Duraklat / Devam et
  [R]     Yeniden başlat
  [B]     Kırmızı balon ve kan ipini aç / kapat
  [J]     Nightmare Maw & Deadlights çene kabus modunu tetikle
  [G]     Gerçeklik yırtılması / Glitch yoğunluğunu değiştir (Kapalı/Düşük/Orta/Kabus)
  [M]     Render modu: Matris / Yoğunluk / Alt-piksel Yarım Blok (▀)
  [Q/Esc] Çıkış
"""
from _path import ROOT  # noqa: F401
from gravitui import App, Layout, Length, Paragraph, Pennywise, Style, VERTICAL, GRAY, RED, YELLOW, WHITE

# Demoda varsayılan olarak en yüksek grafik modu (halfblock), otonom kabus sekansı ve glitch açık başlar!
portrait = Pennywise(style="halfblock", glitch=1, auto_cycle=True)

GLITCH_NAMES = ("Kapalı", "Düşük", "Orta", "Kabus")
MODE_NAMES = {"matrix": "Matris", "density": "Yoğunluk", "halfblock": "Yarım Blok (▀)"}


def draw(buf, dt):
    portrait.tick(dt)
    rows = Layout.split(buf.area, VERTICAL, [Length(1), Length(max(0, buf.height - 2)), Length(1)])

    # Durum bilgisi
    status_state = "Duraklatıldı" if portrait.paused else "Canlı"
    cycle_state = "Otonom Kabus" if portrait.nightmare_cycle else "Manuel"
    balloon_state = "Açık" if portrait.balloon else "Kapalı"
    jaw_state = "Kabus (Açık)" if portrait.jaw_target > 0.5 else "Sinsi"
    glitch_state = GLITCH_NAMES[portrait.glitch_level]
    mode_state = MODE_NAMES.get(portrait.matrix_style, portrait.matrix_style)

    header = (
        f" 🤡 PENNYWISE CINEMATIC NIGHTMARE | {status_state} ({cycle_state}) | "
        f"Çene: {jaw_state} | Deadlights: {'AKTİF' if portrait.jaw_open > 0.2 else 'Uyuyor'} | Mod: {mode_state}"
    )
    Paragraph(header, Style(fg=RED, bg=portrait.BACKGROUND, bold=True)).render(rows[0], buf)

    portrait.render(rows[1], buf)

    footer = " [Space] duraklat  [R] başa dön  [C] kabus döngüsü  [J] çene/deadlights  [B] balon  [M] render stili  [Q/Esc] çıkış"
    Paragraph(footer, Style(fg=GRAY, bg=portrait.BACKGROUND)).render(rows[2], buf)


def on_key(key):
    key = key.lower()
    if key == "space":
        portrait.toggle_pause()
    elif key == "r":
        portrait.restart()
    elif key == "c":
        portrait.toggle_nightmare_cycle()
    elif key == "m":
        portrait.next_matrix_style()
    elif key == "b":
        portrait.toggle_balloon()
    elif key == "j":
        portrait.toggle_jaw()
    elif key == "g":
        portrait.cycle_glitch()
    return key in ("q", "esc")


if __name__ == "__main__":
    App(draw, on_key, fps=30).run()
