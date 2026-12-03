# TASKS — Aktif Görev Takibi

Günlük iş listesi. Stratejik yön [ROADMAP.md](ROADMAP.md), kalıcı kurallar [KNOWLEDGE.md](KNOWLEDGE.md).
Durumlar: `[ ]` açık · `[/]` devam ediyor · `[x]` tamamlandı. DoD: headless test yeşil + changelog kaydı.

## 🚀 Aktif Sprint — Core Docs Uyumu

- [x] Kök `KNOWLEDGE.md` oluştur (ADR + GOTCHA + doğrulama komutları)
- [x] Kök `TASKS.md` oluştur (aktif / backlog / tamamlanan)
- [x] `README.md` doküman tablosuna `DESIGN.md`, `KNOWLEDGE.md`, `TASKS.md`, `AGENTS.md` bağlantılarını ekle
- [x] `brain/knowledge.md` ve `brain/tasks.md` içeriğini kök dosyalarla hizala (tekrar kayıt bırakma)
- [x] Sprint kapanışı: `python -m unittest discover -s tests -t .` çıktısını (219 test, OK) doğrula ve `CHANGELOG.md` `[Unreleased]` altına doküman kaydı düş

## ⏳ Backlog

### v0.2.0 — Etkileşim
- [/] Fare desteği (SGR 1006) ve olay yönlendirme (`MOUSE_ON`/`MOUSE_OFF`, `Terminal(mouse=...)` ve `parse_sgr_mouse` tamamlandı; `App` olay yönlendirmesi açık)
- [ ] Yeniden boyutlandırma olayı (`WINDOW_BUFFER_SIZE_EVENT`, poll yerine)
- [ ] `examples/02` ve `examples/04` üzerinde gerçek Windows Terminal 60 FPS ölçümü (`time.perf_counter` ile kare süresi)

### v0.3.0 — Görsel
- [ ] Canvas3D: Gouraud shading
- [ ] Canvas3D: doku/UV eşleme
- [ ] Canvas3D: wireframe modu
- [ ] OBJ yükleyici
- [ ] Braille alt-piksel canvas üzerinde `Sparkline`, `BarChart`, `LineChart`
- [ ] Animasyon/tween yardımcıları (`ease_in_out`, `spring`)
- [ ] Tema sistemi (renk token'ları `DESIGN.md` ile uyumlu tek kaynaktan)

### v0.4.0 — Paketleme
- [ ] `pyproject.toml` (bağımlılıksız) ve PyPI yayını
- [/] Linux/macOS `termios` raw modu için tam test kapsamı (`Terminal.enter/leave` kaydetme/geri yükleme + mock testleri eklendi; gerçek POSIX TTY doğrulaması açık)
- [ ] Performans: yalnızca kirli satır takibi, sıcak döngüde `array`/`bytearray` tamponları

### Fikirler
- [ ] `StatefulWidget` ayrımı
- [ ] Kareleri `.ansi` dosyasına kaydet/oynat (devlog klipleri)
- [ ] `screenshots/` altına hub + örnek ekran görüntüleri ve README vitrinine bağlantı
- [ ] `--headless` bayrağı: CI'da etkileşimsiz kare doğrulaması (tek kare çiz, çık)

## ✅ Tamamlananlar

### v0.2.0 — Etkileşim (devam)
- [x] `widgets`: `TextInputState`, `TextInput` (yatay kaydırma, yer tutucu, odak imleci, `Block`) ve `Scrollbar` (dikey/yatay) — `gravitui/widgets/input_scroll.py`, `gravitui/__init__.py`, `tests/test_widgets.py`
- [x] `core`: Geniş karakter (`wcwidth` benzeri stdlib `unicodedata`) desteği — `char_width()`, `str_width()`, `Buffer.put_str` devam hücresi (`""`), `DiffWriter.render` devam atlama ve imleç ilerletme (`tests/test_buffer.py`, `tests/test_diff.py`)
- [x] `core`: SGR 1006 fare ayrıştırıcı (`parse_sgr_mouse`, `MOUSE_ON`, `MOUSE_OFF`, `Terminal(mouse=...)`) ve POSIX `termios`/`tty` raw modu kaydetme/geri yükleme (`tests/test_terminal.py`)
- [x] `apps/claude_agent_tree`: Tüm `rich` bağımlılıkları kaldırıldı; saf GraviTUI `Buffer` + `Terminal` + `DiffWriter` 30 FPS dashboard, `AppStore.refresh_live_state()` ile `core/antigravity_state.json` + `core/live_feed.log` (son 8 satır) bağlantısı ve headless testler (`apps/claude_agent_tree/test_agent_tree.py`, `tests/test_apps.py`)

### v0.1.0 — Temel (2026-10-25)
- [x] `core`: `Color` (hex/HSV/lerp), `gradient`, `Style`, `Cell`, `Buffer`, `DiffWriter`, `Terminal`
- [x] `layout`: `Rect`, `Percentage/Length/Ratio/Min/Max/Fill`, `Layout.split` (margin + spacing)
- [x] `widgets`: `Block` (ALL/ROUNDED/DOUBLE/NONE), `Paragraph` (Span/Line + word wrap), `ListWidget`, `TableWidget`, `Gauge`, `Tabs`, `Popup`
- [x] `extensions`: `Canvas3D` (Vector3, Matrix4, Quaternion, küp/d20/oktahedron, z-buffer), `ParticleFX`, `TileMap` (katman + BFS), `Tree`
- [x] `App`: alt-screen + 60 FPS hedefli döngü
- [x] Örnekler 01-04, `tests/` headless paket (69 test), `run.bat` / `run.ps1`

### v0.1.x — Uzantılar ve uygulamalar
- [x] `extensions.flower` — `ProceduralFlower` yaşam döngüsü FSM'i, 4 palet (`test_flower.py`)
- [x] `extensions.eye` — `CyberEye` küre analitiği, saccade/mikro-titreme, 4 palet (`test_eye.py`)
- [x] `extensions.black_hole` — Schwarzschild/foton küresi/ISCO, geodezik merceklenme tablosu, Doppler, Kepler plazması, 5 palet (`test_black_hole.py`)
- [x] BlackHole Aurum kalitesi — `Aurum Amber` varsayılan palet, ACES tonlama + sRGB gama, ikincil disk görüntüsü (`test_black_hole_aurum.py`, 16 test)
- [x] `extensions.pennywise` — `Pennywise` uzantısı + örnek 08 (`test_pennywise.py`)
- [x] `extensions` matematik ayrımı: `black_hole_math/palette/plasma`, `eye_math`, `flower_math`
- [x] `apps/rpg_dice` — 3D çokyüzlü zarlar, DC/kritik başarı motoru
- [x] `apps/office_manager` — 24-bit ofis haritası, çalışan durum makineleri, ekonomi
- [x] `apps/monopoly` — 40 kare tahta + 100.000 oyunluk Monte Carlo ısı haritası
- [x] `apps/stardew_valley` — 8 ekin, 6 alet, 4 mevsim x 28 gün, enerji/çanta/sevkiyat, balıkçılık mini oyunu (47 test)
- [x] `run_hub.py` — tüm uygulamalar için etkileşimli launcher + CLI argümanları
- [x] `tests/test_apps.py` — monorepo motor testleri
- [x] `tests/test_examples.py` — örneklerin import/tek kare doğrulaması

### Dokümantasyon ve altyapı
- [x] Kök dokümanlar: `README`, `ARCHITECTURE`, `ROADMAP`, `CHANGELOG`, `AGENTS`, `LICENSE`, `DESIGN`
- [x] `brain/knowledge.md` + `brain/tasks.md` (kalıcı hafıza ve eski görev listesi)
- [x] `DESIGN.md` — YAML token katmanı (24-bit palet, tipografi, spacing, radii) + bileşen kuralları
- [x] `.github/workflows/ci.yml` — `py_compile` + GravityGuard secret taraması
- [x] `.github/workflows/ci-autofix.yml` — CI hatasında PR açan otomatik düzeltme (varsayılan dala push yok)
- [x] `tools/generate_icon.py` — proje ikonu üretimi
- [x] `screenshots/` ve `assets/` kök klasörleri

## 📌 Notlar

- Test sayısı kanıtı: `python -m unittest discover -s tests -t .` → **250 test, OK** (2026-11-21).
- Backlog maddeleri `ROADMAP.md` sürüm başlıklarıyla birebir eşleşir; roadmap'e yeni mikro madde eklenmez.
- Tamamlanan bir madde işaretlenirken `CHANGELOG.md` `[Unreleased]` güncellenir.
