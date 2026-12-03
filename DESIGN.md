---
name: GraviTUI
version: 1.0.0
theme:
  mode: dark
  palette:
    canvas: "#0A0816"
    surface: "#100E20"
    surfaceRaised: "#231E3C"
    borderSubtle: "#5A508C"
    borderFocus: "#FFC83C"
    primaryAccent: "#FFD750"
    accentSecondary: "#32E6FF"
    textMain: "#E6E6F5"
    textMuted: "#827DA0"
    success: "#5AF096"
    warning: "#F1FA8C"
    danger: "#FF5555"
    info: "#62A2FF"
  contrastTarget: 4.5        # normal metin / arka plan
  colorDepth: truecolor      # 24-bit; 256/16 renk geri dususu yok
  motion:
    targetFps: 60
    redraw: diff-only        # DiffWriter yalnizca degisen hucreleri yazar
    easing: linear
typography:
  family: monospace
  stack: ["Cascadia Mono", "Consolas", "JetBrains Mono", "monospace"]
  sizes:
    caption: 1               # satir (hucre) cinsinden
    body: 1
    title: 1
    display: 3               # ASCII/FIGlet baslik blogu
  lineHeight: 1
  tracking: 0
  weights: [regular, bold]
  numbers: tabular-nums
  case: sentence
  wrap: word
spacing:
  unit: 1                    # 1 terminal hucre = tum bosluklarin atomu
  scale: [0, 1, 2, 3, 4, 6, 8]
radii:
  sm: 0
  md: 0
  lg: 0
  corners:
    none: "┌┐└┘"
    sm: "╭╮╰╯"
    md: "╭╮╰╯"
    lg: "╔╗╚╝"
  note: "Terminal hucresi kare; yuvarlatma yalnizca kose glifiyle temsil edilir."
---

# Design Specification — GraviTUI

Bu dosya projenin **görsel anayasasıdır**. Renk, boşluk veya vurgu kararı buradaki
token'lardan türetilir. Yeni bir ton uydurulmaz; palet `run_hub.py` ve
`gravitui/core/style.py` sabitleriyle birebir aynıdır.

## 1. Visual Atmosphere & Philosophy

**Atmosfer:** Derin mor-siyah bir terminal gecesi; üzerinde tek bir sıcak altın vurgu.
Sahne karadelik estetiğinden gelir (*Aurum*): soğuk boşluk, sıcak olay ufku.
Arayüz sakin ve seyrek; parlaklık yalnızca odaklanan öğeye harcanır.

**İlkeler**

1. **Karanlık zemin, tek vurgu.** `canvas` her zaman en geride. `primaryAccent`
   (altın) yalnızca seçili/aktif öğe, başlık ve birincil aksiyon için. Aynı ekranda
   altın + cyan + magenta aynı ağırlıkta kullanılmaz.
2. **Hücre gerçektir.** Tüm ölçü birimi 1 terminal hücresi. `spacing.unit = 1`;
   `scale` dışında değer yok. Yarım hücre, piksel, gölge, gradyan kenar yok.
3. **Sessiz iskelet.** Paneller ince `borderSubtle` çizgiyle ayrılır; kalın çift çizgi
   (`DOUBLE`) yalnızca en üst seviye tek kapta. Gölge ve dolgu yerine boşluk kullanılır.
4. **İçerik önce.** Süs değil bilgi. Başlık çubuğu tek satır, panel başlığı kenarlığın
   üstüne gömülü (`Block(title=...)`), ayrı header şeridi yok.
5. **Diff disiplini.** Kare 60 FPS hedefli ve yalnızca değişen hücreler yazılır; bu
   yüzden titreyen, her karede yeniden çizilen dekor yasak. Animasyon `dt` ile sürülür.
6. **Renk = anlam, erişilebilirlik şart.** Yeşil/sarı/kırmızı yalnızca durum
   (ok/uyarı/hata) için; dekoratif kullanılmaz. Gövde metni `canvas` üzerinde
   ≥ 4.5:1 kontrast taşır ve durum her zaman metinle (ok/slow/down) de yazılır.

**Token → kod eşlemesi**

| Token | Hex | Kaynak sabit |
|-------|-----|--------------|
| `canvas` | `#0A0816` | `run_hub.COLOR_BG` |
| `surface` | `#100E20` | `run_hub.COLOR_PANEL` |
| `surfaceRaised` | `#231E3C` | `run_hub` seçili satır zemini |
| `borderSubtle` | `#5A508C` | `run_hub.COLOR_BORDER` |
| `borderFocus` | `#FFC83C` | `run_hub.COLOR_BORDER_SEL` |
| `primaryAccent` | `#FFD750` | `run_hub.COLOR_GOLD` |
| `accentSecondary` | `#32E6FF` | `run_hub.COLOR_CYAN` |
| `textMain` | `#E6E6F5` | `run_hub.COLOR_TEXT` |
| `textMuted` | `#827DA0` | `run_hub.COLOR_MUTED` |
| `success` | `#5AF096` | `run_hub.COLOR_GREEN` / `style.GREEN` |
| `warning` | `#F1FA8C` | `style.YELLOW` |
| `danger` | `#FF5555` | `style.RED` |
| `info` | `#62A2FF` | `style.BLUE` |

**Tipografi.** Tek aile: monospace. Hiyerarşi punto ile değil **ağırlık, konum ve
renkle** kurulur (bold başlık, `textMuted` etiket, altın vurgu). Sayısal sütunlar
`tabular-nums` varsayımıyla sağa hizalanır; birimler ayrı sütunda. Metinler Türkçe,
cümle başı büyük harf; ALL-CAPS yalnızca kısa durum etiketlerinde (OK, DOWN).

## 2. Component Guidelines

### Widget sözleşmesi (hepsi için geçerli)

- `render(area, buf)` yalnızca `area` içine yazar, `area.is_empty()` ise sessiz döner.
- Widget stdout'a yazmaz; I/O yalnızca `DiffWriter.flush`.
- `block=` alan widget önce kabuğu çizer, sonra `block.inner(area)` içinde devam eder.
- Odak/selection durumu **stil** ile gösterilir (`bold`, `surfaceRaised`, `borderFocus`);
  konum kaydırması yapılmaz.

### Panels — `Block`

- Varsayılan: `Block(ROUNDED, title, border_style=Style(fg=borderSubtle))`.
- Köşe glifi = `radii` karşılığı: `ROUNDED → sm/md`, `ALL → none`, `DOUBLE → lg`.
- Panel zemini gerekliyse `style=Style(bg=surface)`; aksi halde `canvas` görünür kalır.
- Başlık `border` satırına gömülür, `" başlık "` biçiminde tek boşlukla; başlık metni
  `textMain` + bold, kenarlık `borderSubtle`. Odaktaki panelin kenarlığı `borderFocus`.
- Panel içi minimum boşluk: 1 hücre (`padding=(1,1,1,1)` üst düzey panellerde).

### Tables — `TableWidget`

- Sütun genişlikleri `Length`/`Percentage`/`Fill` ile verilir; `column_spacing = 1`.
- Header: `header_style=Style(bold=True, underline=True)` — tek alt çizgi, ayrı çizgi yok.
- Seçili satır: tüm genişlik `surfaceRaised` dolgu + bold. Hücre bazlı vurgu yok.
- Sayısal hücreler sağa, metin hücreleri sola; hizalama sütun bazında tutarlı.
- Durum hücresi renk + kelime: `ok` → success, `slow` → warning, `down` → danger.
- Satır yüksekliği 1; zebra çizgi yok (diff maliyeti ve gürültü).
- Kaydırma `ListState` ile; seçili satır görünür pencerede tutulur.

### Lists — `ListWidget`

- Seçim işareti `"> "` (2 hücre), seçili olmayan satır aynı genişlikte boşlukla hizalanır.
- Seçili satır bold + `primaryAccent` metin; zemin dolgusu yalnızca tablo/komut
  listelerinde, serbest log listelerinde yok.
- Log/akış listeleri `ListState(None)` ile salt-okunur; en yeni satır altta.

### Statusbars (bileşik)

- Ayrı widget yok; `Block(NONE)` + tek satır `Paragraph(Line([Span...]))` ile kurulur.
- Yükseklik daima 1. Sol: bağlam/başlık (`textMain`). Sağ: kısayollar (`textMuted`).
- Ayırıcı: ` │ ` (ince dikey çizgi, `borderSubtle`). Kısayol biçimi `q çıkış`,
  `↑↓ seç` — tuş adı bold, eylem `textMuted`.
- Durum göstergesi renkli tek karakter + kelime: `● ok`, `▲ slow`, `■ down`.
- Altın vurgu statusbar'da yalnızca tek bir birincil eylemde kullanılır.

### Gauges — `Gauge`

- Varsayılan gradyan `success → warning → danger`; dolgu `bg`, kısmi hücre
  `▏▎▍▌▋▊▉`, boş alan `#32323C`.
- Etiket ortada, bold, `textMain`; yüzde biçimi `%72` (tam sayı, `%` bitişik).
- Tek metrik = tek gauge; aynı satırda 3'ten fazla gauge yok.

### Tabs — `Tabs`

- Biçim: `" Başlık "` + `│` ayırıcı. Aktif sekme bold + underline + `primaryAccent`.
- Pasif sekmeler `textMuted`. Sekme çubuğu tek satır, panel kenarlığına gömülür.
- Sekme sayısı 5'i geçerse kısaltma değil kaydırma/kısaltılmış etiket kullanılır.

### Modals — `Popup` / `Modal`

- Daima `ROUNDED` kabuk, `area.centered(w, h)` ile ortada; arka plan `dim=True`.
- Zemin `surface`, kenarlık `borderFocus`, başlık bold `textMain`.
- Genişlik içeriğe göre: kısa onay 40–56 hücre, form 60–80; terminal genişliğinin
  %80'ini aşmaz. Yükseklik = içerik + 2 (kenarlık), gereksiz dolgu yok.
- Kapatma ipucu statusbar'da değil, modalın alt satırında `textMuted`: `esc kapat`.
- Aynı anda tek modal. Modal açıkken arka plan etkileşimi yok.

### Paragraph & metin

- Gövde `textMain`, ikincil `textMuted`, vurgu `primaryAccent`; üçten fazla renk yok.
- `wrap=True` varsayılan; kod/log bloklarında `wrap=False` + yatay kırpma. `display` başlık (3 satır ASCII) yalnızca launcher'da.

## 3. Do's & Don'ts

**Do's**

- Renkleri bu dosyadaki token'lardan veya `style.py` sabitlerinden al.
- Boşlukla grupla; kenarlık ve dolguyu son çare kullan.
- Tek ekranda tek birincil vurgu rengi (altın) tut.
- Durumu her zaman metinle birlikte renkle kodla.
- Panelleri `ROUNDED` + `borderSubtle` ile kur, odağı `borderFocus` ile göster.
- Sayıları sağa hizala, birimleri ayrı ve `textMuted` yaz.
- Animasyonu `dt` ile sür; kare başına yeni renk/konum sıçraması üretme.
- Türkçe arayüz metni, İngilizce tanımlayıcı.

**Don'ts**

- ❌ Palet dışı hex, rastgele HSV, `Color.random` benzeri üretim.
- ❌ Dekoratif gradyan, gölge, çift kenarlık (`DOUBLE`), zebra satır, kare başına parlama.
- ❌ Kutu içinde kutu içinde kutu; 3 seviyeden derin iç içe panel.
- ❌ Yalnızca renkle anlam vermek (renk körlüğü ve 16 renk terminal).
- ❌ Sabit piksel/hücre koordinatı; layout daima `Layout.split` + constraint.
- ❌ Widget içinde `print`, `sys.stdout`, doğrudan ANSI yazımı.
- ❌ Ekran genişliğini aşan sabit genişlikli tablo/modal.
