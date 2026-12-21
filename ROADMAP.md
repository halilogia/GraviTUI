# Yol Haritası

## v0.1.0 — Temel (tamamlandı)
- [x] core: Color/Style, Cell/Buffer, DiffWriter, Terminal (Windows VT + msvcrt)
- [x] layout: Rect, Constraint, Layout.split
- [x] widgets: Block, Paragraph, List, Table, Gauge, Tabs, Popup
- [x] extensions: Canvas3D, ParticleFX, TileMap, Tree
- [x] 4 örnek, headless testler, `run.bat` / `run.ps1`

## v0.2.0 — Etkileşim (tamamlandı)
- [x] Fare desteği (SGR 1006) ve odak/olay yönlendirme (`App.dispatch_event`, `on_mouse`)
- [x] Yeniden boyutlandırma olayı (`App.run()` içinde `on_resize` callback'i; `WINDOW_BUFFER_SIZE_EVENT` tabanlı okuma opsiyonel geliştirme)
- [x] Metin girişi widget'ı (`TextInput`) ve `Scrollbar`
- [x] Geniş karakter (CJK / emoji) genişlik hesabı (`wcwidth` benzeri `char_width`/`str_width`, stdlib `unicodedata` ile)

## v0.3.0 — Görsel
- [ ] Canvas3D: Gouraud shading, doku/UV, çizgi (wireframe) modu, OBJ yükleyici
- [x] `Sparkline`, `BarChart`, `LineChart` (braille alt-piksel canvas)
- [ ] Animasyon/tween yardımcıları ve tema sistemi

## v0.4.0 — Paketleme & Birleştirme
- [x] `pyproject.toml` (sıfır bağımlılıklı PEP 621 paketleme, `gravitui` CLI giriş noktası; PyPI yayını bekleniyor)
- [x] 7 uygulamanın ortak GraviTUI render motoruna (`Buffer` + `DiffWriter`) alınması ve tek süreçli `run_hub.py`
- [ ] Linux/macOS terminal modu (termios raw) için gerçek ortamda tam test (mock testleri mevcut)
- [ ] Performans: yalnızca kirli satır takibi, ağır döngülerde `array`/bytearray tamponları

## Fikirler (kapsam dışı değil)
- Widget'lar için `StatefulWidget` ayrımı (StatefulWidget mimarisi)
- Kaydet/oynat: karelerin `.ansi` dosyasına kaydı (devlog klipleri için)
