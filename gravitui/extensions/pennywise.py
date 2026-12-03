"""Karakter matrisinden beliren prosedürel Pennywise portresi."""
from __future__ import annotations

import math
from typing import Optional, Tuple

from ..core.buffer import Buffer
from ..core.style import Color, Style
from ..layout.rect import Rect
from ..widgets.base import Widget
from .pennywise_math import (
    COLOR_BG,
    calc_gaze,
    calc_glitch,
    sample_portrait,
)


class Pennywise(Widget):
    """Dosya ve paket gerektirmeyen animasyonlu Pennywise kabus portresi.

    ``tick(dt)`` zamanı ilerletir, çene açılmasını ve bakışları günceller.
    ``render`` yalnızca verilen alana yazar; Matrix, Density ve Halfblock (▀)
    modlarını destekler.
    """

    BACKGROUND = Color(*COLOR_BG)
    GLYPHS = "01:;+=xX#%"
    MATRIX_STYLES = ("matrix", "density", "halfblock")

    def __init__(self, *, seed: int = 11, style: str = "matrix", glitch: int = 0, auto_cycle: bool = False):
        self.seed = int(seed)
        self.time = 0.0
        self.paused = False
        self.matrix_style = style if style in self.MATRIX_STYLES else "matrix"
        self.balloon = True
        self.jaw_target = 0.0
        self.jaw_open = 0.0
        self.glitch_level = glitch
        self.gaze: Tuple[float, float, float] = (0.0, 0.0, 0.5)
        self.nightmare_cycle = auto_cycle  # Varsayılan temel testler için kapalı, demoda açık!
        self.zoom = 1.0
        self.shake_x = 0
        self.shake_y = 0

    @property
    def reveal(self) -> float:
        """Karanlıktan beliren yüzün yumuşatılmış geçiş katsayısı (0.0 - 1.0)."""
        phase = self.time % 12.0
        value = min(1.0, max(0.0, (phase - 2.0) / 3.0),
                    max(0.0, (12.0 - phase) / 2.0))
        return value * value * (3.0 - 2.0 * value)

    def tick(self, dt: float) -> None:
        """Zamanı, otonom kabus fazlarını, çene yırtılmasını ve titreşimleri ilerletir."""
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt sonlu ve negatif olmayan bir sayı olmalı")
        if not self.paused:
            self.time += dt

            # Otonom Kabus FSM Döngüsü (16 saniyelik sinematik korku sekansı)
            if self.nightmare_cycle:
                loop_t = self.time % 16.0
                if loop_t < 3.0:
                    # Faz 1: Karanlıkta sadece alev gözler ve balon
                    self.jaw_target = 0.0
                    self.glitch_level = 0
                    self.zoom = 1.0
                elif loop_t < 7.0:
                    # Faz 2: Tekinsiz tebessüm ve göz süzmesi
                    self.jaw_target = 0.15 * math.sin((loop_t - 3.0) * 0.8)
                    self.glitch_level = 1
                    self.zoom = 1.05
                elif loop_t < 11.5:
                    # Faz 3: Nightmare Maw! Çene sonuna kadar yırtılır, Deadlights parıldar!
                    self.jaw_target = 1.0
                    self.glitch_level = 2
                    self.zoom = 1.15 + 0.05 * math.sin(self.time * 6.0)
                elif loop_t < 13.5:
                    # Faz 4: Jumpscare & Reality Glitch!
                    self.jaw_target = 1.0
                    self.glitch_level = 3
                    self.zoom = 1.35 + 0.10 * math.sin(self.time * 14.0)
                    # Screen Shake (ekran sarsıntısı)
                    self.shake_x = int(math.sin(self.time * 45.0) * 2.5)
                    self.shake_y = int(math.cos(self.time * 55.0) * 1.5)
                else:
                    # Faz 5: Karanlığa geri çekiliş
                    self.jaw_target = 0.0
                    self.glitch_level = 1
                    self.zoom = 1.0
                    self.shake_x = 0
                    self.shake_y = 0

            # Çene açılmasını hedefe doğru yumuşakça yaklaştır
            rate = min(1.0, dt * 6.0)
            self.jaw_open += (self.jaw_target - self.jaw_open) * rate
            self.gaze = calc_gaze(self.time, self.seed)

    def restart(self) -> None:
        """Animasyonu ve kabus fazlarını sıfırlar."""
        self.time = 0.0
        self.jaw_target = 0.0
        self.jaw_open = 0.0
        self.gaze = (0.0, 0.0, 0.5)

    def toggle_pause(self) -> None:
        """Animasyon akışını duraklatır veya devam ettirir."""
        self.paused = not self.paused

    def next_matrix_style(self) -> None:
        """Matris, Yoğunluk ve Alt-piksel Yarım Blok modları arasında geçiş yapar."""
        idx = self.MATRIX_STYLES.index(self.matrix_style) if self.matrix_style in self.MATRIX_STYLES else 0
        self.matrix_style = self.MATRIX_STYLES[(idx + 1) % len(self.MATRIX_STYLES)]

    def toggle_balloon(self) -> bool:
        """Kırmızı balon ve kan ipini açar/kapatır."""
        self.balloon = not self.balloon
        return self.balloon

    def toggle_jaw(self) -> float:
        """Nightmare Maw çene açılmasını ve Deadlights modunu manuel tetikler."""
        self.nightmare_cycle = False  # Manuel müdahale olursa otonom döngüyü askıya al
        self.jaw_target = 1.0 if self.jaw_target < 0.5 else 0.0
        return self.jaw_target

    def toggle_nightmare_cycle(self) -> bool:
        """Otonom sinematik kabus döngüsünü açar/kapatır."""
        self.nightmare_cycle = not self.nightmare_cycle
        return self.nightmare_cycle

    def cycle_glitch(self) -> int:
        """Gerçeklik yırtılması (glitch) yoğunluğunu döngüye alır (0 -> 1 -> 2 -> 3)."""
        self.glitch_level = (self.glitch_level + 1) % 4
        return self.glitch_level

    def _sample_pixel(
        self,
        x: float,
        y: float,
        chroma: float = 0.0,
    ) -> Tuple[Tuple[int, int, int], float]:
        """Kromat sapmalı veya tekil piksel örneklemesi."""
        if chroma > 0.001:
            rgb_r, str_r = sample_portrait(
                x - chroma, y, self.time, self.seed, self.reveal,
                self.jaw_open, self.balloon, self.gaze,
            )
            rgb_gb, str_gb = sample_portrait(
                x + chroma, y, self.time, self.seed, self.reveal,
                self.jaw_open, self.balloon, self.gaze,
            )
            return (rgb_r[0], rgb_gb[1], rgb_gb[2]), max(str_r, str_gb)
        return sample_portrait(
            x, y, self.time, self.seed, self.reveal,
            self.jaw_open, self.balloon, self.gaze,
        )

    def _portrait(self, x: float, y: float):
        """Normalize koordinatlarda renk ve yüzey yoğunluğu (saf örnekleme)."""
        return sample_portrait(
            x, y, self.time, self.seed, self.reveal,
            self.jaw_open, self.balloon, self.gaze,
        )

    def render(self, area: Rect, buf: Buffer) -> None:
        """Pennywise portresini tampona yazar."""
        visible = area.intersect(buf.area)
        if visible.is_empty():
            return
        buf.fill(visible, " ", Style(bg=self.BACKGROUND))
        if area.width < 12 or area.height < 6:
            return

        scale = min(area.width / 2.0, area.height) * self.zoom

        # 1. Alt-piksel Yarım Blok Modu (▀) — Varsayılan ve En Yüksek Çözünürlük
        if self.matrix_style == "halfblock":
            for row in range(visible.y, visible.bottom):
                row_rel = row - area.y + self.shake_y
                shift_x, is_corrupt, chroma = calc_glitch(row, self.time, self.glitch_level)
                y_top = (row_rel * 2 + 0.5 - area.height) / scale
                y_bot = (row_rel * 2 + 1.5 - area.height) / scale
                for col in range(visible.x, visible.right):
                    col_rel = col - area.x + shift_x + self.shake_x
                    x = (col_rel + 0.5 - area.width / 2.0) / scale
                    rgb_top, str_top = self._sample_pixel(x, y_top, chroma)
                    rgb_bot, str_bot = self._sample_pixel(x, y_bot, chroma)
                    c_top = Color(*(int(c * min(1.0, max(0.0, str_top))) for c in rgb_top))
                    c_bot = Color(*(int(c * min(1.0, max(0.0, str_bot))) for c in rgb_bot))
                    glyph = "▀" if not is_corrupt else self.GLYPHS[(col * 7 + row * 13) % len(self.GLYPHS)]
                    buf.set_char(col, row, glyph, Style(fg=c_top, bg=c_bot), clip=area)
            return

        # 2. Standart Karakter Matrisi ve Yoğunluk Modları
        frame = int(self.time * 12)
        ramp = " .:-=+*#%@"
        styles = {}
        for row in range(visible.y, visible.bottom):
            row_rel = row - area.y
            shift_x, is_corrupt, chroma = calc_glitch(row, self.time, self.glitch_level)
            y = (row_rel + 0.5 - area.height / 2.0) / (scale / 2.0)
            for col in range(visible.x, visible.right):
                col_rel = col - area.x + shift_x
                x = (col_rel + 0.5 - area.width / 2.0) / scale
                rgb, strength = self._sample_pixel(x, y, chroma)
                noise = (col * 73 + row * 151 + self.seed * 31 + frame * 17) % 101
                strength *= 0.72 + noise / 360
                if strength < 0.025:
                    continue
                level = min(15, max(1, int(strength * 15)))
                key = (rgb, level)
                if key not in styles:
                    styles[key] = Style(
                        fg=Color(*(int(c * level / 15) for c in rgb)),
                        bg=self.BACKGROUND,
                    )
                if is_corrupt:
                    glyph = self.GLYPHS[(noise + col) % len(self.GLYPHS)]
                elif self.matrix_style == "density":
                    glyph = ramp[min(9, int(strength * 9))]
                else:
                    glyph = self.GLYPHS[noise % len(self.GLYPHS)]
                buf.set_char(col, row, glyph, styles[key], clip=area)
