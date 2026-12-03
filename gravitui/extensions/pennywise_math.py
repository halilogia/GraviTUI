"""Pennywise prosedürel görsel uzantısının saf matematik ve shader modelleri.

Çok katmanlı iğne dişler (Nightmare Maw), Deadlights girdabı, süzülen 3D kırmızı balon,
saccade & çılgın bakış, viskoz kan damlaları ve kromat sapmalı gerçeklik yırtılması (glitch).
"""
from __future__ import annotations

import math
from typing import Optional, Tuple

# --- Sabit Renk Paleti (Design Specification & Horror Tokens) ---
COLOR_BG = (2, 4, 8)
COLOR_SKIN = (192, 203, 211)
COLOR_SKIN_SHADOW = (18, 35, 57)
COLOR_RUFFLE = (145, 164, 180)
COLOR_RUFFLE_SHADOW = (35, 48, 66)
COLOR_HAIR = (155, 51, 22)
COLOR_HAIR_HIGHLIGHT = (205, 80, 24)
COLOR_MAKEUP = (180, 29, 33)
COLOR_BLOOD_FRESH = (220, 30, 36)
COLOR_NOSE = (218, 40, 43)
COLOR_MOUTH_BG = (9, 7, 12)
COLOR_TOOTH_ENAMEL = (235, 228, 195)
COLOR_TOOTH_ROT = (75, 60, 40)
COLOR_TOOTH_BLOOD = (180, 20, 24)
COLOR_IRIS_AMBER = (255, 186, 55)
COLOR_IRIS_RIM = (215, 75, 8)
COLOR_SCLERA = (218, 214, 192)
COLOR_SCLERA_VEIN = (165, 22, 28)
COLOR_PUPIL = (12, 6, 8)
COLOR_DEADLIGHT_1 = (255, 248, 190)
COLOR_DEADLIGHT_2 = (255, 165, 24)
COLOR_DEADLIGHT_3 = (255, 95, 10)
COLOR_BALLOON = (205, 18, 26)
COLOR_BALLOON_SHADOW = (55, 6, 12)
COLOR_BALLOON_SPECULAR = (255, 215, 225)
COLOR_BLOOD_STRING = (125, 18, 22)


def clamp01(v: float) -> float:
    """Değeri 0.0 ile 1.0 arasına sıkıştırır."""
    return min(1.0, max(0.0, v))


def smoothstep(e0: float, e1: float, x: float) -> float:
    """Hermite interpolasyonu."""
    if e1 == e0:
        return 0.0
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def mix_color(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    """İki RGB rengini t oranında karıştırır."""
    t = clamp01(t)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def calc_gaze(t: float, seed: int = 11) -> Tuple[float, float, float]:
    """Saccade göz atlamaları, mikro-tremor ve göz bebeği büyümesi (dilation).

    Dönüş: (gaze_x, gaze_y, dilation).
    t <= 0 iken tam merkeze bakar ve deterministiktir.
    """
    if t <= 0.001:
        return 0.0, 0.0, 0.5
    interval = 1.8
    step = int(t / interval)
    phase = (t % interval) / interval

    def _hash_target(idx: int) -> Tuple[float, float]:
        h = (idx * 2654435761 + seed * 1013904223) & 0xFFFFFFFF
        if (h % 3) == 0:
            return 0.0, 0.0  # Kullanıcıya doğrudan dikilen bakış
        gx = (((h & 0xFF) / 255.0) - 0.5) * 1.3
        gy = ((((h >> 8) & 0xFF) / 255.0) - 0.5) * 0.9
        return max(-0.7, min(0.7, gx)), max(-0.5, min(0.5, gy))

    p0 = _hash_target(step)
    p1 = _hash_target(step + 1)
    saccade_t = smoothstep(0.0, 0.12, phase)
    gx = p0[0] + (p1[0] - p0[0]) * saccade_t
    gy = p0[1] + (p1[1] - p0[1]) * saccade_t

    # Mikro nystagmus titremesi
    gx += 0.022 * math.sin(t * 31.0 + seed)
    gy += 0.018 * math.cos(t * 43.0 + seed)

    dilation = 0.45 + 0.35 * math.sin(t * 1.9 + seed * 0.5)
    return gx, gy, clamp01(dilation)


def calc_glitch(row: int, t: float, glitch_level: int) -> Tuple[int, bool, float]:
    """Glitch yatay satır kayması, karakter bozulması ve kromat sapması.

    Dönüş: (shift_x, is_corrupt, chroma_split).
    """
    if glitch_level <= 0:
        return 0, False, 0.0
    frame = int(t * 16.0)
    h = (frame * 374761393 + row * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    threshold = (0.07, 0.20, 0.42)[min(2, glitch_level - 1)]
    if ((h % 1000) / 1000.0) < threshold:
        shift_mag = (1, 2, 4)[min(2, glitch_level - 1)]
        dir_sign = 1 if (h & 1) else -1
        shift_x = dir_sign * (1 + (h % shift_mag))
        is_corrupt = ((h >> 4) % 100) < (18 * glitch_level)
        chroma = 0.035 * glitch_level
        return shift_x, is_corrupt, chroma
    return 0, False, 0.0


def sample_eye(
    ax: float,
    y: float,
    eye_y: float,
    t: float,
    gaze: Tuple[float, float, float],
    reveal: float,
) -> Optional[Tuple[Tuple[int, int, int], float]]:
    """Göz yuvası içindeki sklera, kan damarları, iris, gözbebeği ve parlamayı hesaplar."""
    eye = ((ax - 0.18) / 0.085) ** 2 + ((y - eye_y) / 0.027) ** 2
    if eye >= 1.0:
        return None

    pulse = 0.83 + 0.17 * math.sin(t * 2.3)
    gx, gy, dilation = gaze
    iris_cx = 0.18 + gx * 0.020
    iris_cy = eye_y + gy * 0.007

    # Gözbebeği dikey yarık / elips hesabı
    slit_half_w = 0.010 * (0.35 + 0.85 * dilation)
    slit_half_h = 0.024
    pupil_dist = ((ax - iris_cx) / slit_half_w) ** 2 + ((y - iris_cy) / slit_half_h) ** 2

    # İris dairesel alanı
    dx_iris = (ax - iris_cx) / 0.048
    dy_iris = (y - iris_cy) / 0.024
    iris_dist = dx_iris * dx_iris + dy_iris * dy_iris

    if pupil_dist < 1.0:
        return COLOR_PUPIL, 0.30
    if iris_dist < 1.0:
        # İris içi parlak kehribar ve dış çerçeve alevi
        edge = smoothstep(0.4, 0.95, iris_dist)
        iris_color = mix_color(COLOR_IRIS_AMBER, COLOR_IRIS_RIM, edge)
        # Parlak specular nokta (sol üst)
        if abs(ax - (iris_cx - 0.014)) < 0.007 and abs(y - (iris_cy - 0.006)) < 0.006:
            return (255, 255, 240), 1.0
        return iris_color, pulse

    # Sklera (kan çanağı kılcal damarlar)
    vein_noise = abs(math.sin(math.atan2(dy_iris, dx_iris) * 7.0 + math.sqrt(eye) * 16.0))
    if vein_noise > 0.70:
        return COLOR_SCLERA_VEIN, pulse * 0.75
    return COLOR_SCLERA, pulse * 0.60


def sample_deadlights(
    x: float,
    y: float,
    mouth_cy: float,
    rx: float,
    ry: float,
    t: float,
    jaw_open: float,
) -> Optional[Tuple[Tuple[int, int, int], float]]:
    """Ağzın derinliklerinde dönen Deadlights girdabını hesaplar."""
    if jaw_open < 0.04:
        return None
    orbit_r = (0.045 + 0.025 * math.sin(t * 3.2)) * min(1.0, jaw_open * 1.4)
    colors = (COLOR_DEADLIGHT_1, COLOR_DEADLIGHT_2, COLOR_DEADLIGHT_3)
    best_color: Optional[Tuple[int, int, int]] = None
    best_glow = 0.0

    for i in range(3):
        ang = t * 4.4 + i * 2.0944
        px = orbit_r * math.cos(ang)
        py = mouth_cy + orbit_r * math.sin(ang) * 0.75
        d_sq = ((x - px) / 0.040) ** 2 + ((y - py) / 0.028) ** 2
        if d_sq < 1.0:
            glow = (1.0 - d_sq) * (0.85 + 0.15 * math.sin(t * 9.0 + i))
            if glow > best_glow:
                best_glow = glow
                best_color = colors[i]

    if best_color is not None:
        return best_color, best_glow * min(1.0, jaw_open * 1.2)
    return None


def sample_fangs(
    x: float,
    y: float,
    mouth_cy: float,
    rx: float,
    ry: float,
    jaw_open: float,
) -> Optional[Tuple[Tuple[int, int, int], float]]:
    """Ağız içindeki çok katmanlı, iğne gibi köpek dişlerini (fangs) hesaplar."""
    if abs(x) >= rx:
        return None
    y_arc = ry * math.sqrt(max(0.0, 1.0 - (x / rx) ** 2))
    y_top_gum = mouth_cy - y_arc
    y_bot_gum = mouth_cy + y_arc

    tooth_pitch = 0.026
    tooth_idx = int((x + 0.6) / tooth_pitch)
    frac = ((x + 0.6) / tooth_pitch - tooth_idx) - 0.5

    # Üst sıra iğne dişler
    d_up = y - y_top_gum
    len_up = (0.065 + 0.035 * abs(math.sin(tooth_idx * 2.1))) * (1.0 + 0.55 * jaw_open)
    if 0.0 <= d_up < len_up:
        half_w = 0.48 * (1.0 - d_up / len_up)
        if abs(frac) < half_w:
            tip_ratio = d_up / len_up
            if tip_ratio > 0.65:
                return COLOR_TOOTH_BLOOD, 0.88
            if d_up < 0.014:
                return COLOR_TOOTH_ROT, 0.75
            return COLOR_TOOTH_ENAMEL, 0.85

    # Alt sıra iğne dişler
    d_dn = y_bot_gum - y
    len_dn = (0.060 + 0.040 * abs(math.cos(tooth_idx * 1.8))) * (1.0 + 0.55 * jaw_open)
    if 0.0 <= d_dn < len_dn:
        half_w = 0.48 * (1.0 - d_dn / len_dn)
        if abs(frac) < half_w:
            tip_ratio = d_dn / len_dn
            if tip_ratio > 0.65:
                return COLOR_TOOTH_BLOOD, 0.88
            if d_dn < 0.014:
                return COLOR_TOOTH_ROT, 0.75
            return COLOR_TOOTH_ENAMEL, 0.85

    # İç kademe dişler (çene açılınca beliren derin çember)
    if jaw_open > 0.30:
        tooth_idx_in = int((x + 0.6 + tooth_pitch * 0.5) / tooth_pitch)
        frac_in = ((x + 0.6 + tooth_pitch * 0.5) / tooth_pitch - tooth_idx_in) - 0.5
        d_in = y - (y_top_gum + 0.04 * jaw_open)
        len_in = 0.050 * jaw_open
        if 0.0 <= d_in < len_in and abs(frac_in) < 0.45 * (1.0 - d_in / len_in):
            return COLOR_TOOTH_ROT, 0.70

    return None


def sample_balloon(
    x: float,
    y: float,
    t: float,
    seed: int = 11,
) -> Optional[Tuple[Tuple[int, int, int], float]]:
    """Süzülen 3D hacimli kırmızı balon ve sallanan kan ipini hesaplar."""
    bx0 = 0.60 + 0.05 * math.sin(t * 0.8 + seed * 0.3)
    by0 = -0.32 + 0.07 * math.cos(t * 0.65 + seed * 0.4)
    rx, ry = 0.17, 0.23

    # Armut biçimli balon geometrisi
    pear = 1.0 + 0.22 * ((y - by0) / ry)
    bx = (x - bx0) / (rx * max(0.5, pear))
    by = (y - by0) / ry
    b_dist = bx * bx + by * by

    if b_dist < 1.0:
        bz = math.sqrt(max(0.0, 1.0 - b_dist))
        # Sol-üst ışık kaynağı
        diffuse = clamp01(bx * (-0.52) + by * (-0.62) + bz * 0.58)
        spec = clamp01(bx * (-0.35) + by * (-0.42) + bz * 0.83) ** 14
        base_c = mix_color(COLOR_BALLOON_SHADOW, COLOR_BALLOON, diffuse)
        final_c = mix_color(base_c, COLOR_BALLOON_SPECULAR, spec * 0.85)
        return final_c, 0.92

    # Balon düğümü
    knot_y = by0 + ry * 0.96
    if 0.0 <= y - knot_y < 0.035 and abs(x - bx0) < 0.024 * (1.0 - (y - knot_y) / 0.035):
        return (160, 14, 20), 0.85

    # Uçuşan kan ipi
    if y > knot_y:
        dy_s = y - by0
        str_x = bx0 + 0.038 * math.sin(dy_s * 8.5 - t * 2.2) + 0.016 * math.sin(dy_s * 18.0 + t * 4.1)
        if abs(x - str_x) < 0.0085:
            return COLOR_BLOOD_STRING, 0.85

    return None


def sample_portrait(
    x: float,
    y: float,
    t: float,
    seed: int = 11,
    reveal: float = 1.0,
    jaw_open: float = 0.0,
    balloon: bool = True,
    gaze: Optional[Tuple[float, float, float]] = None,
) -> Tuple[Tuple[int, int, int], float]:
    """Tüm portre unsurlarını normalize koordinatlarda hesaplayan saf örnekleyici."""
    if gaze is None:
        gaze = calc_gaze(t, seed)

    # 1. Kırmızı Balon
    if balloon:
        balloon_sample = sample_balloon(x, y, t, seed)
        if balloon_sample is not None:
            return balloon_sample

    sway = 0.025 * math.sin(t * 0.8)
    x -= sway

    # 2. Omuzlar ve Pileli Palyaço Yakalığı
    if 0.60 < y < 1.02 and abs(x) < 0.82 - 0.25 * (y - 0.6):
        fold = 0.35 + 0.65 * abs(math.sin(math.atan2(x, y - 0.5) * 19))
        if y < 0.83 - 0.15 * abs(x):
            return COLOR_RUFFLE, reveal * fold * 0.8
        return COLOR_RUFFLE_SHADOW, reveal * (0.3 + fold * 0.35)

    # 3. Turuncu/Kızıl Saçın Kanatları
    hair = ((abs(x) - 0.47) / 0.29) ** 2 + ((y + 0.34) / 0.53) ** 2
    if hair < 1 and abs(x) > 0.30 + 0.12 * max(0, -y):
        strand = 0.55 + 0.45 * abs(math.sin(36 * x + 13 * y))
        return COLOR_HAIR, reveal * strand * (1 - hair * 0.5)

    # 4. Yüz Şekli ve Çene
    # Çene açılınca yüzün alt kısmı hafifçe uzar
    jaw_stretch = 0.08 * jaw_open if y > 0.2 else 0.0
    face = (x / (0.43 - 0.10 * max(0, y))) ** 2 + ((y + 0.14 - jaw_stretch) / 0.79) ** 2
    if face > 1:
        return COLOR_SKIN_SHADOW, 0.035

    shade = 0.40 + 0.60 * math.sqrt(max(0, 1 - face))
    color, intensity = COLOR_SKIN, reveal * shade
    ax = abs(x)

    # 5. Kaşlar ve Karanlık Göz Çukurları
    eye_y = -0.18 - 0.23 * (ax - 0.18)
    socket = ((ax - 0.18) / 0.135) ** 2 + ((y - eye_y) / 0.095) ** 2
    if socket < 1.7:
        color, intensity = (17, 19, 25), 0.08 * reveal
    if abs(y - (eye_y - 0.095)) < 0.022 and 0.08 < ax < 0.31:
        color, intensity = (12, 12, 16), 0.2 * reveal

    # 6. Gözler (yüz belirmeden önce de yanar)
    eye_sample = sample_eye(ax, y, eye_y, t, gaze, reveal)
    if eye_sample is not None:
        return eye_sample

    # 7. Kırmızı Makyaj ve Viskoz Kan Damlaları
    stripe_x = 0.18 + 0.10 * math.sin(max(0.0, y + 0.12) * 5.0)
    if -0.55 < y < 0.37 + 0.15 * jaw_open and abs(ax - stripe_x) < 0.020:
        color, intensity = COLOR_MAKEUP, reveal * 0.90

    # Makyajdan süzülen viskoz kan damlaları
    drip_progress = (t * 0.32 + (1.0 if x > 0 else 0.5)) % 1.0
    drip_y = -0.15 + drip_progress * 0.65
    if ((ax - stripe_x) / 0.024) ** 2 + ((y - drip_y) / 0.030) ** 2 < 1.0:
        color, intensity = COLOR_BLOOD_FRESH, reveal * 0.98

    # 8. Palyaço Burnu
    if (x / 0.073) ** 2 + ((y - 0.12) / 0.065) ** 2 < 1:
        color, intensity = COLOR_NOSE, reveal

    # 9. Nightmare Maw (Çene Deformasyonu, İğne Dişler ve Deadlights)
    mouth_base_y = 0.37 - 1.5 * x * x
    mouth_cy = mouth_base_y + 0.18 * jaw_open
    rx = 0.25 + 0.07 * jaw_open
    ry = 0.095 + 0.24 * jaw_open
    dist_mouth = (x / rx) ** 2 + ((y - mouth_cy) / ry) ** 2

    # Dudak çerçevesi
    if dist_mouth < 1.35:
        color, intensity = (160, 23, 31), reveal * 0.85

    # Ağız boşluğu ve iç yapılar
    if dist_mouth < 0.92:
        color, intensity = COLOR_MOUTH_BG, reveal * 0.30

        # Deadlights ışık girdabı
        dl_sample = sample_deadlights(x, y, mouth_cy, rx, ry, t, jaw_open)
        if dl_sample is not None:
            dl_color, dl_glow = dl_sample
            color, intensity = dl_color, max(intensity, reveal * dl_glow)

        # Sivri köpek ve iğne dişler
        fang_sample = sample_fangs(x, y, mouth_cy, rx, ry, jaw_open)
        if fang_sample is not None:
            f_color, f_strength = fang_sample
            color, intensity = f_color, reveal * f_strength

    return color, intensity
