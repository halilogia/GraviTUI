# KNOWLEDGE — Mimari Değişmezler ve Tuzaklar

Oturumlar arası kalıcı mühendislik hafızası. Kural: **kanıt yoksa iddia yok.**
Her madde kısa, neden-sonuç odaklı ve dosya/komut kanıtlıdır. Gizli anahtar/token yazılmaz.
Ayrıntılı anlatım: [ARCHITECTURE.md](ARCHITECTURE.md) · görsel kurallar: [DESIGN.md](DESIGN.md)

## 1. Mimari kararlar (ADR)

### [ADR-01] Sıfır pip bağımlılığı
Çerçeve yalnızca Python stdlib kullanır; Windows'ta `msvcrt`/`ctypes`, POSIX'te `select`/`termios`.
Yeni bağımlılık eklenmez. Sebep: `run_hub.py` ve tüm uygulamalar kurulumsuz çalışır.
Kanıt: `README.md` Gereksinimler, `gravitui/core/terminal.py`.

### [ADR-02] Tek yönlü bağımlılık
`extensions -> widgets -> core/layout`. `core` ve `layout` hiçbir widget'ı içe aktarmaz;
`layout` ile `core` arasındaki tek temas `Rect`'tir. Döngüsel import = mimari ihlal.

### [ADR-03] Widget'lar yalnızca `Buffer`'a yazar
Widget `render` içinde stdout'a, `print`'e veya terminal nesnesine dokunulmaz.
Sebep: `tests/` gerçek terminal olmadan (headless) çalışır; 301 test ~3 sn'de biter.
stdout'a yazan tek yer `Terminal` ve `DiffWriter.flush`.

### [ADR-04] Diff tabanlı tek yazma
`DiffWriter.render(buf)` önceki kare kopyasıyla hücre hücre karşılaştırır; ardışık değişen
hücreler tek imleç atlamasıyla yazılır, stil değişmedikçe SGR tekrarlanmaz. İlk kare ve
boyut değişimi `\x1b[2J` ile tam çizilir. Kare başına stdout yazımı burada toplanır.

### [ADR-05] Widget sözleşmesi
`render(area: Rect, buf: Buffer)` — `area` dışına yazmaz (`clip=` kullanır), `area.is_empty()`
ise sessizce döner. `block=` alan widget'lar önce bloğu çizer, sonra `block.inner(area)` içinde
devam eder. Sözleşmeyi bozan widget layout'u bozmaz, komşu panelleri kirletir.

### [ADR-06] Public API tek kapıdan
Dışa açılan sınıflar `gravitui/__init__.py` içinde listelenir. Yeni public sınıf hem modülüne
hem `__init__.py`'ye eklenir; aksi halde örnekler `from gravitui import ...` yapamaz.

### [ADR-07] Matematik ile render ayrı dosyada
Ağır görsel uzantılarda hesap saf modüle taşınır: `black_hole_math.py`, `black_hole_palette.py`,
`black_hole_plasma.py`, `eye_math.py`, `flower_math.py`. Sebep: SRP (tek sorumluluk) +
saf fonksiyonların terminal olmadan test edilebilmesi (`test_black_hole*`, `test_eye`, `test_flower`).

### [ADR-08] Uygulama motoru terminalden bağımsız
`apps/*` içinde oyun/ekonomi durumu (`game.py`, model modülleri) terminalden ayrıdır; TUI yalnızca
çizer. Sebep: `tests/test_apps.py` ve `apps/stardew_valley/test_stardew*.py` headless çalışır.

### [ADR-09] Dosya boyu ve doküman bütçesi
Kaynak dosyalarda sabit satır sınırı yoktur; SRP (1 dosya, 1 görev) esastır. Kök dokümanlar ≤200 satır.
Büyük sınıflar `black_hole` örneğinde olduğu gibi palet/plazma/matematik olarak ayrıştırılır.

### [ADR-10] Türkçe metin, İngilizce tanımlayıcı
Kullanıcıya görünen metinler, yorumlar ve dokümanlar Türkçe; sınıf/fonksiyon/değişken adları
İngilizce. Karışık isimlendirme kod aramasını (grep/token-lens) bozar.

## 2. Tuzaklar (GOTCHA)

### [GOTCHA-01] Windows'ta ANSI sessizce çalışmaz
Eski `conhost` VT işlemeyi kapalı tutar. `enable_windows_vt()`:
`SetConsoleMode(handle, mode | 0x0004)` (ENABLE_VIRTUAL_TERMINAL_PROCESSING) + `SetConsoleOutputCP(65001)`.
Windows Terminal'de genelde açıktır, bu yüzden hata yalnızca eski konsolda görünür.

### [GOTCHA-02] UTF-8 çıktı ayrıca zorlanmalı
Kod sayfası tek başına yetmez; `sys.stdout.reconfigure(encoding="utf-8")` gerekir. Aksi halde
`▀`, `─`, `│` ve Türkçe karakterler bozulur (`DiffWriter` 24-bit renklerle birlikte yazar).

### [GOTCHA-03] `msvcrt.getwch()` özel tuşlarda iki çağrı döner
Önek `\x00` veya `\xe0`, ardından kod gelir (`H`=yukarı, `P`=aşağı...). Tek çağrı okuyan döngü
ok tuşlarını kaçırır ve tuşları kaydırır. `translate_key()` saf fonksiyondur, `test_terminal.py` doğrular.

### [GOTCHA-04] Alt-screen ve imleç `finally` ile geri alınmalı
`\x1b[?1049h` sonrası istisna olursa terminal bozuk kalır. `App.run` çıkışta `\x1b[?1049l` +
`\x1b[?25h` yazar; bu temizlik `finally` bloğundadır, kaldırılmaz.

### [GOTCHA-05] SGR sızıntısı
Her SGR dizisi `0` ile başlar. Stil değişmediğinde yeniden yazılmaz; ama `0` ile sıfırlamadan
stil değiştirmek önceki rengi sonraki hücrelere taşır (diff bunu görmez, çünkü hücre eşittir).

### [GOTCHA-06] Layout kalan pikseli son esnek parçaya verir
Tam sayı bölmede artan hücre son esnek parçaya eklenir; böylece parçalar toplamı daima `area`'ya eşit
olur (1 hücrelik boşluk/taşma olmaz). `Min(n)` kalanı alır, `Max(n)` doyunca kalan diğer esnek
parçalara akar; `_solve` döngüsü bunun için tekrarlanır.

### [GOTCHA-07] Canvas3D ışığı -z yönünde olmalı
Kamera orijinde +z'ye bakar; kameraya dönük yüz normali -z bileşenlidir. Işık `(-0.4, 0.7, -1)`
seçilir. `+z` verilirse tüm yüzler yalnızca ambient alır ve model düz siyah görünür.

### [GOTCHA-08] Mesh yüzleri dışa bakan CCW olmalı
Ters sıralı üçgen backface culling'de kaybolur. Testler normalin merkezden dışa baktığını doğrular;
yeni mesh eklerken normali test et, gözle karar verme.

### [GOTCHA-09] Terminal hücresi ~1:2'dir
Kare piksel için hücre başına iki dikey piksel: `▀` (fg = üst, bg = alt). Tek karakter = tek piksel
kullanılırsa görsel dikey olarak gerilir.

### [GOTCHA-10] `run.bat` içinde `"%~dp0"` tırnağı kaçırır
Yol sonundaki `\` kapanış tırnağını escape eder. Çözüm: `pushd "%~dp0"`. Yol boşluk içerdiği için
tırnak korunur; `run.ps1` aynı davranışı test eder.

### [GOTCHA-11] Test komutu `-t .` olmadan paket kökünü bulamaz
Doğru komut: `python -m unittest discover -s tests -t .`. `-t .` proje kökünü top-level dizin yapar;
aksi halde `tests` paketi import edilemez.

### [GOTCHA-12] Kabuk kodlaması ve heredoc
Git Bash'te Türkçe/tırnaklı çok satırlı heredoc ayrıştırma hatası verebilir; dosyaları yazma aracıyla
oluşturmak güvenlidir. PowerShell çıktısında Türkçe bozulursa bu dosya kodlaması değil konsol
kod sayfası sorunudur — dosyayı UTF-8 okuma aracıyla doğrula.

### [GOTCHA-13] 60 FPS bir hedeftir, gerçek terminal ölçümü ayrıdır
`App` döngüsü 60 FPS hedefler ve `DiffWriter` ile yazımı azaltır. Headless `Buffer` + `DiffWriter`
performansı `tools/bench_diff.py` ile `io.StringIO` üzerinde tekrarlanabilir şekilde ölçülür
(Windows 11, Python 3.13.14 — `120x36` seyrek diff: `2,382.5 FPS`, `0.420 ms/kare`, `81.0 B/kare`;
değişmeyen kare: `0.0 B/kare`; tam çizim: `104.8 FPS`, `9.543 ms/kare`; grafikler: `234.9 FPS`, `4.257 ms/kare`;
`160x50` tam çizim: `56.1 FPS`, `17.815 ms/kare`).
Ancak bu sayılar ConPTY/Windows Terminal I/O gecikmesini içermez; gerçek terminalde "60 FPS çalışıyor"
iddiası ayrı bir ConPTY ölçümü olmadan kanıtsızdır.

### [GOTCHA-14] ESC tek bayt olarak çözülmez
`\x1b` anında `esc`e çevrilirse ok tuşları ve SGR fare dizileri parçalanır; SGR fare dizisindeki
ilk bayt modal kapatabilir. `Terminal.poll_key()` ESC sonrası `_ESC_TIMEOUT` (30 ms)
ile CSI/SS3 dizisinin final baytını okur; SGR fare `\x1b[<...M/m` tam string olarak döner
(`test_terminal.py`, `test_app_events.py`).

### [GOTCHA-15] Geniş karakterin eş hücresi yetim bırakılmaz
`put_str` geniş karakteri sol hücreye, `""` devam hücresini sağa yazar. `set_cell` sol veya sağ
hücreyi ezerken `_break_wide_at()` eş hücreyi boşluğa çevirir; aksi halde `DiffWriter` `""`
hücresini atladığı için terminalde hayalet parça kalır. İkinci sütunu tampon/clip dışında kalan
geniş karakter hiç yazılmaz (`test_buffer.py`, `test_diff.py`).

## 3. Doğrulama

```powershell
python -m unittest discover -s tests -t .   # 301 test, ~3 sn, OK
python tools/bench_diff.py                  # headless Buffer + DiffWriter benchmark
python run_hub.py                           # etkileşimli tek süreçli launcher
python run_hub.py blackhole                 # tek uygulama
```

CI (`.github/workflows/ci.yml`): `compileall` + headless `unittest` paketi + GravityGuard secret taraması
(Anthropic API anahtarı, GitHub PAT ve AWS access key önekleri). `ci-autofix.yml` yalnızca PR açar,
varsayılan dala push etmez, test atlayamaz.

## 4. Değişiklik kontrol listesi

1. Davranış değiştiyse headless test ekle; testler yeşil olmadan commit yok.
2. Görünür özellik → `CHANGELOG.md` `[Unreleased]`.
3. Yeni public sınıf → `gravitui/__init__.py`.
4. Dosya birden fazla sorumluluk taşıyorsa SRP'ye göre böl (`_math`/`_palette` deseni).
5. Bu dosyaya yeni kural/tuzak eklerken `ADR-xx` / `GOTCHA-xx` numarası ver ve kanıtını yaz.
