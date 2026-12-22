# TASKS — Aktif Görev Takibi

Günlük iş listesi. Stratejik yön [ROADMAP.md](ROADMAP.md), kalıcı kurallar [KNOWLEDGE.md](KNOWLEDGE.md).
Durumlar: `[ ]` açık · `[/]` devam ediyor · `[x]` tamamlandı. DoD: headless test yeşil + changelog kaydı.

## 🚀 Aktif Sprint — v1.1.0 Dokümantasyon ve Release

- [x] `v1.1.0` sürümünü `pyproject.toml`, `gravitui/__init__.py` ve `DESIGN.md` içinde eşitle
- [x] `CHANGELOG.md` `[Unreleased]` birikimini `[1.1.0] - 2026-12-22` altına taşı ve düzeltmeleri ekle
- [x] `ROADMAP.md`, `TASKS.md`, `KNOWLEDGE.md`, `ARCHITECTURE.md` içeriğini güncel durum ve 301 testle hizala
- [x] README'yi CI/release rozetleri, doğru test komutu ve topluluk bağlantılarıyla güncelle
- [x] `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue/PR şablonları ekle
- [x] CI'ya tüm kaynaklar için `compileall` ve `unittest` adımları ekle
- [x] `v1.1.0` annotated tag, GitHub release ve depo meta verilerini yayınla

## ⏳ Backlog

### v1.2+ — Görsel ve performans
- [ ] Canvas3D: Gouraud shading, doku/UV eşleme, wireframe modu, OBJ yükleyici
- [ ] Animasyon/tween yardımcıları (`ease_in_out`, `spring`) ve tek kaynaklı tema sistemi
- [ ] Gerçek Windows Terminal 60 FPS I/O ölçümü (ConPTY gecikmesi dahil)
- [ ] Linux/macOS `termios` raw modu için gerçek TTY doğrulaması
- [ ] Performans: yalnızca kirli satır takibi, sıcak döngüde `array`/`bytearray` tamponları

### Paketleme ve geliştirici deneyimi
- [ ] PyPI yayını
- [ ] `--headless` bayrağı: CI'da etkileşimsiz kare doğrulaması
- [ ] Stateful widget ayrımı
- [ ] Kareleri `.ansi` dosyasına kaydet/oynat (devlog klipleri)
- [ ] `screenshots/` altına Hub + örnek ekran görüntüleri ve README vitrini

## ✅ Tamamlananlar

### v1.1.0 — Grafikler, Birleşik Hub ve Kararlılık (2026-12-22)
- [x] `widgets.charts`: `Sparkline`, `BarChart`, `LineChart` + NaN/Inf güvenliği (`tests/test_charts.py`)
- [x] `pyproject.toml`: sıfır bağımlılıklı PEP 621 paketleme ve `gravitui` CLI giriş noktası
- [x] 7 uygulamanın ortak motora taşınması ve tek süreçli `run_hub.py` (`tests/test_hub_router.py`)
- [x] `App.dispatch_event()`, `on_mouse`, `on_resize`, `mouse` desteği (`tests/test_app_events.py`)
- [x] POSIX/Windows CSI, SS3 ve SGR fare dizileri; ok/özel tuş çevirisi (`tests/test_terminal.py`)
- [x] Geniş karakter eş hücre temizliği ve sağ kenar/clip kırpması (`tests/test_buffer.py`, `tests/test_diff.py`)
- [x] CI test adımı, topluluk dosyaları, README, `v1.1.0` tag ve GitHub release

### v1.0.0 — İlk Kararlı Sürüm (2026-12-05)
- [x] `core`: Color/Style, Cell/Buffer, DiffWriter, Terminal (Windows VT + msvcrt, POSIX raw)
- [x] `layout`: Rect, Constraint, Percentage/Length/Ratio/Min/Max/Fill, Layout.split
- [x] `widgets`: Block, Paragraph, List, Table, Gauge, Tabs, Popup, Modal, TextInput, Scrollbar
- [x] `extensions`: Canvas3D, ParticleFX, TileMap, Tree, ProceduralFlower, CyberEye, Pennywise, BlackHole
- [x] Uygulamalar: `rpg_dice`, `office_manager`, `monopoly`, `stardew_valley`, `claude_agent_tree`, `github_disk`, `repo_guard`
- [x] Örnekler 01–08, `run_hub.py`, `run.bat` / `run.ps1`, `tests/` headless paket
- [x] `gitignore` + `tools/generate_icon.py`, `tools/bench_diff.py`, `.github/workflows/ci.yml`, `ci-autofix.yml`

### Dokümantasyon ve altyapı
- [x] Kök dokümanlar: `README`, `ARCHITECTURE`, `ROADMAP`, `CHANGELOG`, `KNOWLEDGE`, `TASKS`, `AGENTS`, `DESIGN`, `LICENSE`
- [x] `brain/knowledge.md` + `brain/tasks.md` (kalıcı hafıza ve eski görev listesi)
- [x] `DESIGN.md` — YAML token katmanı (24-bit palet, tipografi, spacing, radii) + bileşen kuralları
- [x] `.github/workflows/ci.yml` — derleme + test + GravityGuard secret taraması
- [x] `.github/workflows/ci-autofix.yml` — CI hatasında PR açan otomatik düzeltme (varsayılan dala push yok)

## 📌 Notlar

- Test sayısı kanıtı: `python -m unittest discover -s tests -t .` → **301 test, OK** (2026-12-22).
- Backlog maddeleri `ROADMAP.md` başlıklarıyla uyumludur.
- Tamamlanan bir madde işaretlenirken `CHANGELOG.md` `[Unreleased]` güncellenir.
