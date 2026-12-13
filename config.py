import json
import sys
from pathlib import Path
from typing import Any, Dict, FrozenSet, Tuple

DEFAULT_SETTINGS_TEXT = """# KeepGoingWell Ayarlar ve Kısayollar / Settings & Shortcuts
# Not / Note: Dil, Ses, Rastgele Sıra ve Başlangıç ayarlarını sağ alttaki
# sistem tepsisi simgesinden de kolayca değiştirebilirsiniz.
# You can also change Language, Audio, Shuffle and Auto-Start directly
# from the system tray icon!
#
# Dil / Language: TR (Türkçe) veya/or EN (English)
# Açık-Kapalı / On-Off: EVET / HAYIR  veya/or  YES / NO

# --- GENEL AYARLAR / GENERAL SETTINGS ---
DIL = TR
VIDEO_KLASORU = videos
GENISLIK_YUZDESI = 40
SES_ACIK = EVET
RASTGELE_SIRA = HAYIR
SON_VIDEODAN_DEVAM = HAYIR
OTOMATIK_KAPANMA_SANIYE = 0
WINDOWS_ILE_BASLAT = EVET

# --- KISAYOL AYARLARI / SHORTCUTS ---
# Tuş örnekleri / Key examples:
#   PAGE_UP, PAGE_DOWN, HOME, END, INSERT, DELETE
#   F1 - F12 (örn/ex: F8, F9), A - Z, 0 - 9
#   SPACE, TAB, ESC, ENTER, UP, DOWN, LEFT, RIGHT
#   CTRL, ALT, SHIFT (veya/or LCTRL, RCTRL, LALT, RALT, LSHIFT, RSHIFT)
#
# Çoklu tuş için + kullanın / Use + for combos (örn/ex: CTRL + F + 3).
# Devre dışı bırakmak için YOK veya NONE yazın.

AC_KISAYOLU = PAGE_UP + PAGE_DOWN
SONRAKI_VIDEO = PAGE_UP
ONCEKI_VIDEO = YOK
"""

DEFAULT_CONFIG: Dict[str, Any] = {
    "language": "TR",
    "videos_dir": "videos",
    "window_width_percent": 40.0,
    "audio_enabled": True,
    "shuffle": False,
    "resume_last_video": False,
    "auto_close_seconds": 0.0,
    "auto_start": True,
}

VK_MAP: Dict[str, int] = {
    "PAGE_UP": 0x21,
    "PAGEUP": 0x21,
    "PGUP": 0x21,
    "PRIOR": 0x21,
    "PAGE_DOWN": 0x22,
    "PAGEDOWN": 0x22,
    "PGDN": 0x22,
    "NEXT": 0x22,
    "END": 0x23,
    "HOME": 0x24,
    "LEFT": 0x25,
    "UP": 0x26,
    "RIGHT": 0x27,
    "DOWN": 0x28,
    "INSERT": 0x2D,
    "INS": 0x2D,
    "DELETE": 0x2E,
    "DEL": 0x2E,
    "SPACE": 0x20,
    "TAB": 0x09,
    "ENTER": 0x0D,
    "RETURN": 0x0D,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "BACKSPACE": 0x08,
    "SHIFT": 0x10,
    "LSHIFT": 0xA0,
    "RSHIFT": 0xA1,
    "CTRL": 0x11,
    "CONTROL": 0x11,
    "LCTRL": 0xA2,
    "RCTRL": 0xA3,
    "ALT": 0x12,
    "MENU": 0x12,
    "LALT": 0xA4,
    "RALT": 0xA5,
    "CAPSLOCK": 0x14,
}
for _i in range(1, 25):
    VK_MAP[f"F{_i}"] = 0x6F + _i
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    VK_MAP[_c] = ord(_c)
for _d in "0123456789":
    VK_MAP[_d] = ord(_d)


def get_app_dir() -> Path:
    """Uygulamanın çalıştığı klasörü döndürür (PyInstaller .exe uyumlu)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_resource_path(filename: str) -> Path:
    """Paket içi (PyInstaller _MEIPASS) veya uygulama klasöründeki kaynak yolunu döndürür."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass_path = Path(getattr(sys, "_MEIPASS")) / filename
        if meipass_path.exists():
            return meipass_path
    return get_app_dir() / filename


def get_settings_path() -> Path:
    return get_app_dir() / "ayarlar.txt"


def get_state_path() -> Path:
    return get_app_dir() / "state.json"


def _parse_bool(val: str, default: bool) -> bool:
    v = val.strip().upper()
    if v in {"EVET", "TRUE", "1", "ACIK", "AÇIK", "ON", "YES"}:
        return True
    if v in {"HAYIR", "FALSE", "0", "KAPALI", "OFF", "NO"}:
        return False
    return default


def _parse_combo(expr: str) -> FrozenSet[int]:
    """'PAGE_UP + PAGE_DOWN' gibi bir ifadeyi VK kodları kümesine çevirir."""
    cleaned = expr.strip().upper()
    if not cleaned or cleaned in {"YOK", "NONE", "OFF", "KAPALI"}:
        return frozenset()

    vks = set()
    for part in cleaned.split("+"):
        token = part.strip().replace(" ", "_")
        if not token:
            continue
        if token in VK_MAP:
            vks.add(VK_MAP[token])
        elif token.startswith("0X"):
            try:
                vks.add(int(token, 16))
            except ValueError:
                pass
    return frozenset(vks)


def load_all_settings() -> Tuple[Dict[str, Any], Tuple[FrozenSet[int], FrozenSet[int], FrozenSet[int]]]:
    """ayarlar.txt dosyasından hem genel ayarları hem de kısayolları okur."""
    settings_path = get_settings_path()
    if not settings_path.exists():
        try:
            settings_path.write_text(DEFAULT_SETTINGS_TEXT, encoding="utf-8")
        except OSError:
            pass

    config = dict(DEFAULT_CONFIG)
    open_keys: FrozenSet[int] = frozenset({0x21, 0x22})
    next_keys: FrozenSet[int] = frozenset({0x21})
    prev_keys: FrozenSet[int] = frozenset()

    if settings_path.exists():
        try:
            for raw_line in settings_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                k = key.strip().upper()
                v = value.strip()

                if k in {"DIL", "LANGUAGE"}:
                    lang = v.upper()
                    if lang in {"EN", "ENGLISH"}:
                        config["language"] = "EN"
                    elif lang in {"TR", "TURKCE", "TÜRKÇE", "TURKISH"}:
                        config["language"] = "TR"
                elif k in {"VIDEO_KLASORU", "VIDEOS_DIR"} and v:
                    config["videos_dir"] = v
                elif k in {"GENISLIK_YUZDESI", "WIDTH_PERCENT"}:
                    try:
                        config["window_width_percent"] = max(10.0, min(95.0, float(v)))
                    except ValueError:
                        pass
                elif k in {"SES_ACIK", "AUDIO_ENABLED"}:
                    config["audio_enabled"] = _parse_bool(v, True)
                elif k in {"RASTGELE_SIRA", "SHUFFLE"}:
                    config["shuffle"] = _parse_bool(v, False)
                elif k in {"SON_VIDEODAN_DEVAM", "RESUME_LAST_VIDEO"}:
                    config["resume_last_video"] = _parse_bool(v, False)
                elif k in {"OTOMATIK_KAPANMA_SANIYE", "AUTO_CLOSE_SECONDS"}:
                    try:
                        config["auto_close_seconds"] = max(0.0, float(v))
                    except ValueError:
                        pass
                elif k in {"WINDOWS_ILE_BASLAT", "AUTO_START"}:
                    config["auto_start"] = _parse_bool(v, True)
                elif k in {"AC_KISAYOLU", "OPEN_SHORTCUT"}:
                    parsed = _parse_combo(v)
                    if parsed:
                        open_keys = parsed
                elif k in {"SONRAKI_VIDEO", "NEXT_VIDEO"}:
                    next_keys = _parse_combo(v)
                elif k in {"ONCEKI_VIDEO", "PREV_VIDEO"}:
                    prev_keys = _parse_combo(v)
        except OSError:
            pass

    return config, (open_keys, next_keys, prev_keys)


def update_setting_in_file(setting_key: str, new_value: str, alt_key: str = "") -> None:
    """ayarlar.txt içindeki tek bir ayarı yorumları bozmadan günceller."""
    settings_path = get_settings_path()
    if not settings_path.exists():
        try:
            settings_path.write_text(DEFAULT_SETTINGS_TEXT, encoding="utf-8")
        except OSError:
            return

    try:
        lines = settings_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return

    targets = {setting_key.strip().upper()}
    if alt_key:
        targets.add(alt_key.strip().upper())

    updated = False
    new_lines = []
    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k, _ = stripped.split("=", 1)
            k_upper = k.strip().upper()
            if k_upper in targets:
                new_lines.append(f"{k_upper} = {new_value}")
                updated = True
                continue
        new_lines.append(raw_line)

    if not updated:
        new_lines.append(f"{setting_key.strip().upper()} = {new_value}")

    try:
        settings_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    except OSError:
        pass


def resolve_videos_dir(config: Dict[str, Any]) -> Path:
    """Ayarlardaki video klasörü yolunu mutlak Path'e çevirir ve yoksa oluşturur."""
    raw_path = str(config.get("videos_dir", "videos")).strip() or "videos"
    path = Path(raw_path)
    if not path.is_absolute():
        path = get_app_dir() / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_last_video() -> str:
    """Son oynatılan video dosya adını state.json içinden okur."""
    state_path = get_state_path()
    if not state_path.exists():
        return ""
    try:
        with state_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return str(data.get("last_video", ""))
    except (OSError, json.JSONDecodeError):
        return ""


def save_last_video(filename: str) -> None:
    """Son oynatılan video dosya adını state.json içine kaydeder."""
    state_path = get_state_path()
    try:
        with state_path.open("w", encoding="utf-8") as f:
            json.dump({"last_video": filename}, f, indent=4, ensure_ascii=False)
    except OSError:
        pass
