# KeepGoingWell

[Türkçe](#türkçe) | [English](#english)

**Developer / Geliştirici:** Lesthn

---

## Türkçe

Hedeflerinizi hatırlatan kısa videoları Windows ekranında çerçevesiz, kontrolsüz ve GIF gibi sonsuz döngüde oynatan hafif masaüstü uygulaması.

### Özellikler
- **Çerçevesiz ve Her Zaman Üstte:** Başlık çubuğu, kenarlık, görev çubuğu simgesi veya oynatma kontrolü yoktur.
- **Kesintisiz Döngü ve Geçiş:** Siyah ekran veya takılma olmadan sonsuz döngüde oynar; videonun en-boy oranına göre ekranın ortasında yeniden boyutlanır.
- **Sistem Tepsisinden Kolay Yönetim:** Sağ alttaki tepsi simgesine sağ tıklayarak **Dil (Türkçe / English)**, **Ses Açık**, **Rastgele Sıra**, **Windows ile Başlat** ayarlarını tek tıkla değiştirebilir, `ayarlar.txt` dosyasını açıp yenileyebilirsiniz.
- **Global Kısayollar (`ayarlar.txt`):**
  - Pencere kapalıyken **Page Up + Page Down** (aynı anda): Video penceresini açar.
  - Pencere açıkken **Page Up**: Sonraki videoya geçer (arkadaki pencereyi kaydırmaz).
  - **Videoya tek tık / dokunuş:** Pencereyi kapatır; dinleyici arka planda çalışmaya devam eder.

### Kurulum ve Çalıştırma
1. Videolarınızı (`.mp4`, `.mkv`, `.webm`, `.mov`, `.avi`) `videos` klasörüne ekleyin.
2. `KeepGoingWell.exe` (veya Python ile çalıştırmak için `baslat.bat`) dosyasına çift tıklayın.

### Görev Yöneticisi ve Kaldırma
- Uygulama arka planda çalıştığı için Windows **Görev Yöneticisi**'nde `KeepGoingWell.exe` (veya `pythonw.exe`) ve **Başlangıç uygulamaları** sekmesinde `KeepGoingWell` olarak görünür.
- Kaldırmak için **`kaldir.bat`** dosyasına çift tıklayıp `E` ile onaylamanız yeterlidir (`videos` klasörünüze dokunulmaz).

### Ayarlar (`ayarlar.txt`)
Tüm ayarları ve kısayolları `ayarlar.txt` içinden (veya temel ayarları doğrudan sistem tepsisinden) yönetebilirsiniz:
- `DIL`: `TR` veya `EN`
- `VIDEO_KLASORU`: Video klasörü yolu (`videos`)
- `GENISLIK_YUZDESI`: Pencere genişliği ekran yüzdesi (`40`)
- `SES_ACIK`: `EVET` / `HAYIR`
- `RASTGELE_SIRA`: `EVET` / `HAYIR`
- `SON_VIDEODAN_DEVAM`: `EVET` / `HAYIR`
- `OTOMATIK_KAPANMA_SANIYE`: Belirtilen saniye sonunda otomatik kapat (`0` = kapalı)
- `WINDOWS_ILE_BASLAT`: `EVET` / `HAYIR`
- `AC_KISAYOLU`, `SONRAKI_VIDEO`, `ONCEKI_VIDEO`: İstediğiniz tuş veya `CTRL + F + 3` gibi çoklu kombinasyonlar (`YOK` ile devre dışı).

---

## English

A lightweight Windows desktop app that plays short goal-reminder videos in a borderless, always-on-top, infinite loop like a GIF.

### Features
- **Borderless & Always on Top:** No title bar, borders, taskbar icon, or playback controls.
- **Seamless Loop & Transitions:** Plays in an infinite loop with no black screen on switch, automatically resizing and centering to each video's aspect ratio.
- **System Tray Controls:** Right-click the tray icon to toggle **Language (Türkçe / English)**, **Audio Enabled**, **Shuffle Order**, **Start with Windows**, or open/reload `ayarlar.txt`.
- **Global Shortcuts (`ayarlar.txt`):**
  - While closed, press **Page Up + Page Down** together: Opens the video window.
  - While open, press **Page Up**: Switches to the next video (without scrolling background apps).
  - **Single click / tap on the video:** Closes the window while the background listener stays active.

### Setup & Usage
1. Place your video files (`.mp4`, `.mkv`, `.webm`, `.mov`, `.avi`) in the `videos` folder.
2. Double-click `KeepGoingWell.exe` (or `baslat.bat` if running with Python).

### Task Manager & Uninstall
- Because it runs silently in the background, it appears in Windows **Task Manager** as `KeepGoingWell.exe` (or `pythonw.exe`) and in **Startup apps** as `KeepGoingWell`.
- To uninstall, double-click **`kaldir.bat`** and confirm with `E` (your `videos` folder is preserved).

### Settings (`ayarlar.txt`)
You can manage basic toggles directly from the **system tray**, or edit `ayarlar.txt` (both Turkish and English keys/values are supported, e.g. `YES`/`NO`, `NONE`):
- `DIL` / `LANGUAGE`: `TR` or `EN`
- `VIDEO_KLASORU` / `VIDEOS_DIR`: Videos folder path (`videos`)
- `GENISLIK_YUZDESI` / `WIDTH_PERCENT`: Window width percentage of screen (`40`)
- `SES_ACIK` / `AUDIO_ENABLED`: `YES` / `NO`
- `RASTGELE_SIRA` / `SHUFFLE`: `YES` / `NO`
- `SON_VIDEODAN_DEVAM` / `RESUME_LAST_VIDEO`: `YES` / `NO`
- `OTOMATIK_KAPANMA_SANIYE` / `AUTO_CLOSE_SECONDS`: Auto-close after N seconds (`0` = off)
- `WINDOWS_ILE_BASLAT` / `AUTO_START`: `YES` / `NO`
- `AC_KISAYOLU` / `OPEN_SHORTCUT`, `SONRAKI_VIDEO` / `NEXT_VIDEO`, `ONCEKI_VIDEO` / `PREV_VIDEO`: Single keys or combos like `CTRL + F + 3` (`NONE` to disable).

---

## License / Lisans
[MIT](LICENSE) © 2026 Lesthn
