# Gereksiz Olarak Algılanan Klasörler

Bu belge, **GitHub Disk Analizi & Temizleyici** uygulamasının hangi klasörleri "gereksiz" (güvenle silinebilir) olarak işaretlediğini ve hangilerini **bilerek koruduğunu** açıklar.

## 1. Gereksiz Olarak Algılanan Klasörler

Aşağıdaki klasörler kaynak kodunuzu veya derlenmiş (build) çıktılarınızı içermez; yalnızca paket yöneticisi veya geliştirici araçlarının indirdiği/ürettiği önbellek ve sanal ortam dosyalarıdır:

| Klasör Adı | Kategori | Açıklama | Silinirse Nasıl Geri Gelir? |
| :--- | :--- | :--- | :--- |
| `node_modules` | Node.js Bağımlılıkları | npm/yarn/pnpm ile indirilen üçüncü parti paketler. Genellikle GB'larca yer kaplar. | `npm install` (veya `pnpm install` / `yarn`) |
| `.venv`, `venv` | Python Sanal Ortam | Projeye özel kurulan Python paketleri. | `uv venv` / `python -m venv .venv` ve bağımlılık kurulumu |
| `__pycache__` | Python Önbellek | Python'un derlediği `.pyc` bayt kodu önbelleği. | Python çalıştırılınca otomatik yeniden oluşur |
| `.pytest_cache` | Pytest Önbellek | Test çalıştırma geçmişi ve önbelleği. | `pytest` çalıştırılınca otomatik oluşur |
| `.mypy_cache` | Mypy Önbellek | Tip kontrolü önbelleği. | `mypy` çalıştırılınca otomatik oluşur |
| `.ruff_cache` | Ruff Önbellek | Linter/formatter önbelleği. | `ruff` çalıştırılınca otomatik oluşur |
| `.tox`, `.nox` | Python Test Ortamı | `tox` / `nox` çoklu sürüm test ortamları. | `tox` veya `nox` çalıştırılınca otomatik oluşur |
| `.hypothesis` | Hypothesis Önbellek | Hypothesis test örnek veritabanı ve önbelleği. | Testler çalıştırılınca otomatik oluşur |
| `.turbo` | Turborepo Önbellek | Monorepo görev önbelleği. | `turbo` çalıştırılınca otomatik oluşur |
| `.vite` | Vite Önbellek | Vite ön-paketleme önbelleği. | Geliştirme sunucusu açılınca otomatik oluşur |
| `.parcel-cache` | Parcel Önbellek | Parcel bundler önbelleği. | Parcel çalıştırılınca otomatik oluşur |
| `.swc` | SWC Önbellek | SWC derleyici/transpiler önbelleği. | Derleme veya geliştirme sunucusuyla oluşur |
| `.docusaurus` | Docusaurus Önbellek | Docusaurus dokümantasyon önbellek dosyaları. | `docusaurus` çalıştırılınca otomatik oluşur |
| `.cache` | Araç Önbelleği | Çeşitli CLI/derleyici/model araçlarının geçici önbelleği. | İlgili araç çalıştırılınca otomatik oluşur |

> **Not:** Örneğin `node_modules` içindeki başka bir `node_modules` ayrı bir satır olarak tekrar sayılmaz; üstteki ana `node_modules` klasörü tüm alt boyutlarıyla birlikte tek kalem olarak gösterilir.

## 2. Bilerek Hariç Tutulan Build Klasörleri

Tekrar build almak zorunda kalmaman için aşağıdaki derleme/çıktı klasörleri **gereksiz olarak işaretlenmez** (yalnızca "En Büyük Klasörler" sekmesinde boyutlarını görebilirsin):

- `build`, `dist`, `out` (Genel frontend/backend derleme çıktıları)
- `target` (Rust/Cargo ve Maven derleme çıktıları)
- `bin`, `obj` (.NET / C# derleme çıktıları)
- `.next`, `.nuxt` (Next.js / Nuxt.js build çıktıları)
- `.godot`, `.gradle`, `.dart_tool` (Oyun motoru ve mobil derleme çıktıları)

## 3. Tüm Gereksizleri Tek Seferde Silme Komutu

- **TUI içinde:** `G` tuşuna bas veya **Gereksiz Klasörler** sekmesindeki **"Tüm Gereksizleri Sil (G)"** butonuna tıkla. Açılan onay penceresinde tüm klasörler ve kazanılacak GB gösterilir; **Çöp Kutusuna Taşı** veya **Kalıcı Sil** seçebilirsin.
- **Komut satırından (TUI açmadan):**
  ```bat
  .venv\Scripts\python.exe -m github_disk_tui "%USERPROFILE%\Desktop\GitHub" --clean-all-junk
  ```
- **Ek CLI Seçenekleri (`--clean-all-junk` ile):**
  - `--dry-run`: Onay istemeden ve hiçbir klasörü silmeden, silinecek klasörleri ve kazanılacak toplam alanı (GB) önizler.
  - `--min-size-mb <MB>`: Yalnızca belirtilen MB değerine eşit veya daha büyük gereksiz klasörleri listeler ve temizler (varsayılan: `0.0`).

  Örnek (10 MB üzeri klasörleri silmeden önizle):
  ```bat
  .venv\Scripts\python.exe -m github_disk_tui "%USERPROFILE%\Desktop\GitHub" --clean-all-junk --dry-run --min-size-mb 10
  ```
