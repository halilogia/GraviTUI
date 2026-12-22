# Changelog

[Keep a Changelog](https://keepachangelog.com/) biçimi, [SemVer](https://semver.org/).

## [Unreleased]

## [1.1.0] - 2026-12-22

- **CI autofix (`.github/workflows/ci-autofix.yml`):** when CI fails on a push, Claude reproduces the failure, fixes the root cause with a test and opens a PR from `ci-autofix/<sha>`. It never pushes to the default branch and may not skip tests, loosen checks or add suppression comments. Needs the `CLAUDE_CODE_OAUTH_TOKEN` secret; without it the job skips.

### Eklendi
- **Faz 3 — Grafik widget'ları ve sıfır bağımlılıklı paketleme (288 headless test OK):**
  - `widgets.charts`: `Sparkline` (`▁▂▃▄▅▆▇█`), `BarChart` (8 alt-seviye/hücre, etiket + kompakt değer) ve `LineChart` (2×4 Unicode Braille alt-piksel Bresenham çizgi) — `gravitui/widgets/__init__.py` ve `gravitui/__init__.py` üzerinden dışa açık (`tests/test_charts.py`, 19 test).
  - `pyproject.toml`: PEP 621 uyumlu, `dependencies = []` sıfır bağımlılıklı paketleme (`setuptools>=68.0`), `pip install -e .` ve `gravitui = "run_hub:main"` CLI giriş noktası.
- **Faz 2 — Olay döngüsü ve tek süreçli Hub (269 headless test OK):**
  - `App` (`gravitui/app.py`): geriye dönük uyumlu `on_mouse`, `on_resize`, `mouse` parametreleri; `dispatch_event(key)` ile `ctrl+c` ve SGR 1006 fare olaylarının (`parse_sgr_mouse`) headless test edilebilir yönlendirmesi (`tests/test_app_events.py`, 6 test).
  - `run_hub.py`: `subprocess` kaldırıldı; uygulamalar `importlib.util`/`runpy` ile tek paylaşılan Python sürecinde `run_in_process()` üzerinden çalışır (`os.getcwd()`, `sys.path`, `sys.argv` ve geçici `sys.modules` kaydı `finally` içinde geri yüklenir; `tests/test_hub_router.py`, 7 test).
- **Faz 1 — 7 uygulamanın ortak GraviTUI motorunda birleştirilmesi:**
  - Yeni portlanan saf GraviTUI uygulamaları: `apps/github_disk` (GB disk analizi ve Çöp Kutusu güvenli temizlik) ve `apps/repo_guard` (secret, PII ve repo hijyen tarayıcısı) (`tests/test_unified_apps.py`).
  - Eski uygulamalar ortak `gravitui.Buffer` + `gravitui.DiffWriter` motoruna taşındı: `apps/rpg_dice`, `apps/office_manager`, `apps/monopoly` (ham VT/özel diff kalıntıları temizlendi; `monopoly_colors.enable_vt` -> `gravitui.enable_windows_vt`).
- `extensions.pennywise` 2.0: "Nightmare Maw" çok katmanlı iğne dişler, Deadlights turuncu-kehribar ışık girdabı, süzülen 3D hacimli parlak kırmızı balon ve sallanan kan ipi ("You'll Float Too"), saccade göz atlamaları, kan çanağı kılcal damarlı sklera ve yırtıcı göz bebeği genişlemesi (dilation), makyajdan süzülen viskoz kan damlaları, yatay satır kaymalı kromat sapması (reality glitch), alt-piksel yarım blok (`▀`) TrueColor render modu. Matematik `gravitui/extensions/pennywise_math.py` saf modülüne taşındı (ADR-07 & ADR-09 uyumu). `examples/08_pennywise.py` içerisine `B` (balon), `J` (çene/deadlights), `G` (glitch), `M` (render modu) etkileşimleri eklendi (`tests/test_pennywise.py`, 253 headless test OK).
- v0.2.0 etkileşim ve uygulama entegrasyonları (250 headless test OK, `gravitui/__init__.py` üzerinden dışa açık):
  - `core.buffer` & `core.diff`: stdlib `unicodedata` ile sıfır bağımlılıklı `char_width()` ve `str_width()` (`wcwidth` benzeri 0/1/2 genişlik hesabı); `Buffer.put_str` içinde geniş karakter devam hücresi (`""`), `DiffWriter.render` içinde devam hücresi atlama ve genişlik kadar imleç ilerletme (`tests/test_buffer.py`, `tests/test_diff.py`).
  - `core.terminal`: SGR 1006 fare desteği (`MOUSE_ON`, `MOUSE_OFF`, `Terminal(mouse=False)`, `parse_sgr_mouse()`) ve POSIX `termios`/`tty` raw modu durum kaydetme/geri yükleme (`Terminal.enter()`/`leave()`, headless güvenli + mock testleri, `tests/test_terminal.py`).
  - `widgets.input_scroll`: `TextInputState` (imleç, ekleme/silme, `handle_key`), `TextInput` (yatay kaydırma, yer tutucu, odak imleci, `Block` desteği) ve orantılı dikey/yatay `Scrollbar` (`tests/test_widgets.py`).
  - `apps/claude_agent_tree`: tüm `rich` bağımlılıkları kaldırıldı; saf GraviTUI `Buffer` + `Terminal` + `DiffWriter` ile 30 FPS TUI (`render_dashboard`, `build_dashboard_layout`), `AppStore.refresh_live_state()` ile `core/antigravity_state.json` ve `core/live_feed.log` (son 8 satır) canlı durum bağlantısı (`apps/claude_agent_tree/test_agent_tree.py`, `tests/test_apps.py`).
- Core doküman uyumu: kök `KNOWLEDGE.md` (ADR-01..10 mimari değişmezler, GOTCHA-01..13 tuzaklar,
  doğrulama komutları) ve kök `TASKS.md` (aktif sprint / backlog / tamamlananlar) eklendi.
  `README.md` core docs tablosu `DESIGN.md`, `KNOWLEDGE.md`, `TASKS.md`, `AGENTS.md` bağlantılarını içerir;
  `brain/knowledge.md` ve `brain/tasks.md` kök dosyalara yönlendirir. 219 headless test OK.
- `apps/stardew_valley`: Stardew Valley temalı çiftçilik RPG'si (24-bit TrueColor, 32x18 çiftlik). 8 ekinli `CROP_DATABASE`
  (5 büyüme aşaması, yeniden hasat), 6 alet (çapa, sulama kabı 40 su, balta, kazma, tırpan, olta), 4 mevsim x 28 gün takvim
  (06:00 başlangıç, 00:00 "Geç oldu!", 02:00 bayılma), 270 enerji / 500g / 12 slotluk çanta, sevkiyat kutusu ve gece özeti,
  Pierre'in Mağazası (mevsimlik tohum al, ürün sat), balıkçılık mini oyunu. Motor (`game.py`) terminalden bağımsız ve headless
  test edilir; `run_hub.py` madde 10 (`stardew`, hızlı tuş `0`), `apps/stardew_valley/test_stardew*.py` (47 test).
- `extensions.black_hole`: `BlackHole` — Interstellar Gargantua karadeliği. Schwarzschild olay ufku/foton küresi (1.5 Rs)/
  gölge (3√3/2 Rs)/ISCO analitiği, önceden hesaplanmış geodezik süpürme tablosu ile yerçekimsel merceklenme (gölgenin üstünde
  ve altında bükülen yaylar), Doppler ışınımı (`g = √(1-1.5Rs/r)/(1+Ωx sin i)`, sol taraf mavi/parlak, sağ kızıl/sönük),
  Keplerian `Ω ~ r^-1.5` plazma türbülansı, orbital Lorentz faktörü ve Miller gezegeni zaman oranı (1 saat = 7 yıl).
  Alt-piksel yarım blok (`▀`) ve ASCII yoğunluk modu, eğim/azimut/kütle/disk boyutu/dönüş hızı kontrolleri, 4 palet
  (`Gargantua Gold`, `Hawking Blue`, `Crimson Singularity`, `Cyber Matrix`). Matematik `black_hole_math.py` içinde.
  Örnek 07, `run_hub.py` madde 9 ve `tests/test_black_hole.py`.
- `extensions.black_hole` Aurum kalitesi (TwoHorizonsWallpaper `aurum.js`/`shaders.js` uyumu): varsayılan palet **`Aurum Amber`**
  (takma adlar `aurum`, `aerum`, `amber`): `uCool/uMid/uHot` = (0.52,0.14,0.03)/(1.00,0.48,0.12)/(1.00,0.85,0.52), gain 1.1,
  Doppler 1.05, rIn=3 (ISCO), rOut=8.4, eğim 0.10 rad ufuk üstü (kutuptan ~84.3°). Disk `diskSample` formülüyle boyanır
  (`T^2.2 · turb · g^3.2`, sıcaklık-ton karışımı, ön-arka alfa birleşimi) ve ACES filmik tonlama + sRGB gama ile 24-bit
  TrueColor'a çevrilir; birincil + ikincil (merceklenmiş) disk görüntüsü birlikte çizilir (`rings=2`).
  Yeni yapı taşları: `black_hole_palette.py` (`tone` paletleri, `tone_hue`, `tone_map`), `black_hole_plasma.py` (azimutta
  periyodik fbm dokusu + akış-haritası karışımlı Keplerian diferansiyel dönüş, kayma sarılıp titremez), `black_hole_math.py`
  (`deflection_angle` Bozza/tablo/zayıf alan, `sky_angle` gerçek Einstein görüntülü gökyüzü merceklenmesi,
  `photon_ring_weight` çözünürlükten bağımsız ~1 piksel ince foton halkası, `aurum_temperature/aurum_edge`,
  `doppler_factor(strength=)`). `BlackHole.apply_preset()` palet geometrisini geri yükler; örnek 07'de `C` palet geçişi
  (5 palet), `P` önayara dönüş. `tests/test_black_hole_aurum.py` (16 test, toplam 204).
- `apps/`: Üç ana bağımsız TUI projesinin GraviTUI monoreposuna entegrasyonu:
  - `apps/rpg_dice`: 3D çokyüzlü RPG zarları, DC/Zorluk kontrolleri, kritik başarı parçacıkları.
  - `apps/office_manager`: 24-bit ofis haritası, çalışan durum makineleri ve ekonomik simülasyon.
  - `apps/monopoly`: 40 kare klasik tahta + 100.000 oyunluk Monte Carlo analitiği ve ısı haritası.
- `run_hub.py`: Tüm uygulama ve demoları interaktif 24-bit TrueColor terminal menüsünden veya CLI argümanlarıyla başlatan evrensel launcher.
- `tests/test_apps.py`: Monorepo uygulamalarının çekirdek motor ve model birim testleri (114/114 test).
- `extensions.eye`: `CyberEye` — karakter matrisinden prosedürel 3D siber göz: küre analitiği (`z=√(R²-x²-y²)`, eğrilik
  gölgelemesi), parabolik göz kapakları, yumuşak göz kırpma, bakışa bağlı iris/lif/gözbebeği (dilation) ve parlama noktası,
  saccade + mikro-titreme + nefes, "cyber" (harf/rakam/matematik sembolü) ve "density" glif stilleri, 4 TrueColor palet
  (`Amber / Kehribar`, `Siber Yeşil / Matrix`, `Kanlı Ay / Kızıl`, `Sayborg Mavisi`). Matematik `eye_math.py` içinde.
  Örnek 06 ve `tests/test_eye.py`.
- `extensions.flower`: `ProceduralFlower` — Filiz → Sap/Yaprak → Tomurcuk → Açılış → Tam Zambak yaşam döngüsü (FSM),
  gerilimli (`ease_out_back`) taç yaprak açılışı, nefes animasyonu, polen parçacıkları, kutsal geometri
  yörünge çemberleri (braille), 4 TrueColor palet (`Zambak`, `Siber Lotus`, `Altın Orkide`, `Ruh Zambağı`).
  Matematik/tuval yardımcıları `flower_math.py` içinde. Örnek 05 ve `tests/test_flower.py`.

### Düzeltildi
- **Terminal kaçış dizileri:** `Terminal.poll_key()` POSIX'te `\x1b` sonrası kısa zaman aşımıyla CSI/SS3 ve SGR fare dizilerinin tamamını okuyor; ok/Home/End/Delete/PageUp/PageDown tuşları standart adlara çevriliyor, `\x1b[<...M/m` fare olayları bölünmeden dönüyor. Windows'ta legacy tarama kodları korunurken VT dizileri de destekleniyor (`tests/test_terminal.py`, `tests/test_app_events.py`).
- **Geniş karakter hücreleri:** `Buffer.set_cell()` / `put_str()` bir geniş karakterin sol veya sağ hücresini ezerken eş hücresini boşluğa çeviriyor; ikinci sütunu tampon veya clip sınırına sığmayan geniş karakterler yazılmıyor (`tests/test_buffer.py`, `tests/test_diff.py`).
- **Grafik NaN/Inf güvenliği:** `_format_value()`, `Sparkline` ve `BarChart` sonlu olmayan değerleri çökmeden 0/boş olarak işliyor (`tests/test_charts.py`).
- Denetim düzeltmeleri: `sys.modules` çakışması, filtre geri dönüşü, SGR sızıntısı, LineChart NaN koruması, Hub `CURSOR_SHOW` geçişi ve 12–13 hızlı tuşları.
- Test paketi **301 headless test** ile genişletildi; CI artık tüm kaynakları derleyip headless test paketini çalıştırıyor.

## [1.0.0] - 2026-12-05

### Eklendi
- İlk v1.0.0 GitHub sürümü: sıfır bağımlılıklı 24-bit TrueColor Python TUI motoru, `DiffWriter`, Flexbox layout, temel widget'lar, `Canvas3D`, uygulamalar ve interaktif Hub.

## [0.1.0] - 2026-10-25

### Eklendi
- `core`: `Color` (hex/HSV/lerp), `gradient`, `Style`, `Cell`, `Buffer`, `DiffWriter`, `Terminal`
  (Windows VT100 + UTF-8, alt-screen, imleç, `msvcrt` klavye).
- `layout`: `Rect`, `Percentage/Length/Ratio/Min/Max/Fill`, `Layout.split` (margin + spacing).
- `widgets`: `Block` (ALL/ROUNDED/DOUBLE/NONE, başlık hizalama, padding), `Paragraph`
  (Span/Line, word wrap, hizalama, scroll), `ListWidget`, `TableWidget`, `Gauge`, `Tabs`, `Popup`.
- `extensions`: `Canvas3D` (Vector3, Matrix4, Quaternion, Mesh3D küp/d20/oktahedron, flat shading,
  z-buffer), `ParticleFX` (burst/storm, shake, glitch), `TileMap` (katman + BFS), `Tree`.
- `App`: 60 FPS döngü yardımcısı.
- Örnekler 01-04, 69 headless birim testi, `run.bat`, `run.ps1`.
- Core dokümanlar: README, ARCHITECTURE, ROADMAP, CHANGELOG, KNOWLEDGE, TASKS, AGENTS, LICENSE (GPL-3.0).
