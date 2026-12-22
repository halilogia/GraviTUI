# Yol Haritası

Güncel sürüm: **v1.1.0** (2026-12-22). Sürüm kayıtları [CHANGELOG.md](CHANGELOG.md) içindedir.

## v1.1.0 — Grafikler, Birleşik Hub ve Kararlılık (tamamlandı, 2026-12-22)
- [x] `Sparkline`, `BarChart`, `LineChart` (2×4 Braille alt-piksel canvas) ve NaN/Inf güvenliği
- [x] `pyproject.toml` (sıfır bağımlılıklı PEP 621 paketleme, `gravitui` CLI giriş noktası)
- [x] 7 uygulamanın ortak `Buffer` + `DiffWriter` motoruna taşınması ve tek süreçli `run_hub.py`
- [x] `App` olay yönlendirmesi (`dispatch_event`, `on_mouse`, `on_resize`, `mouse`)
- [x] POSIX/Windows CSI, SS3 ve SGR fare dizilerinin bölünmeden okunması
- [x] Geniş karakter (CJK/emoji) eş hücre temizliği ve sınır kırpması
- [x] CI'da tüm kaynakların derlenmesi + 301 headless test
- [x] Profesyonel README, topluluk dosyaları, GitHub release ve sürüm etiketi

## v1.0.0 — İlk Kararlı Sürüm (tamamlandı, 2026-12-05)
- [x] core: Color/Style, Cell/Buffer, DiffWriter, Terminal (Windows VT + msvcrt, POSIX raw)
- [x] layout: Rect, Constraint, Layout.split
- [x] widgets: Block, Paragraph, List, Table, Gauge, Tabs, Popup, Modal, TextInput, Scrollbar
- [x] extensions: Canvas3D, ParticleFX, TileMap, Tree, Flower, CyberEye, BlackHole, Pennywise
- [x] Uygulamalar, örnekler 01–08, headless testler, `run.bat` / `run.ps1`

## Planlanan iyileştirmeler (v1.2+)
- [ ] Canvas3D: Gouraud shading, doku/UV eşleme, wireframe modu, OBJ yükleyici
- [ ] Animasyon/tween yardımcıları (`ease_in_out`, `spring`) ve tek kaynaklı tema sistemi
- [ ] Linux/macOS `termios` raw modu için gerçek TTY doğrulaması
- [ ] Performans: yalnızca kirli satır takibi, sıcak döngüde `array`/`bytearray` tamponları
- [ ] PyPI yayını
- [ ] `--headless` bayrağı: CI'da etkileşimsiz kare doğrulaması
- [ ] Stateful widget ayrımı
- [ ] Kareleri `.ansi` dosyasına kaydet/oynat (devlog klipleri)
- [ ] README vitrinine Hub ve örnek ekran görüntüleri ekle
