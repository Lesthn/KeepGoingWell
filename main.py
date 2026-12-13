import ctypes
import os
import random
import sys
import winreg
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QPolygon
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from config import (
    get_resource_path,
    get_settings_path,
    load_all_settings,
    load_last_video,
    resolve_videos_dir,
    save_last_video,
    update_setting_in_file,
)
from keyboard_hook import GlobalKeyboardHook
from video_window import VideoWindow, scan_videos

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "KeepGoingWell"

UI_TEXT = {
    "TR": {
        "tooltip": "KeepGoingWell (ayarlar sistem tepsisinden ve ayarlar.txt üzerinden düzenlenebilir)",
        "hook_err_title": "Başlatma Hatası",
        "hook_err_body": "Global klavye kancası (WH_KEYBOARD_LL) kurulamadı.",
        "open_video": "Videoyu Aç",
        "open_folder": "Video Klasörünü Aç",
        "edit_settings": "Ayarları Düzenle (ayarlar.txt)",
        "reload_settings": "Ayarları Yenile",
        "audio": "Ses Açık",
        "shuffle": "Rastgele Sıra (Shuffle)",
        "autostart": "Windows ile Başlat",
        "language_menu": "Dil / Language",
        "quit": "Çıkış",
    },
    "EN": {
        "tooltip": "KeepGoingWell (configure via system tray or ayarlar.txt)",
        "hook_err_title": "Startup Error",
        "hook_err_body": "Could not install global keyboard hook (WH_KEYBOARD_LL).",
        "open_video": "Open Video",
        "open_folder": "Open Videos Folder",
        "edit_settings": "Edit Settings (ayarlar.txt)",
        "reload_settings": "Reload Settings",
        "audio": "Audio Enabled",
        "shuffle": "Shuffle Order",
        "autostart": "Start with Windows",
        "language_menu": "Language / Dil",
        "quit": "Exit",
    },
}


def get_autostart_command() -> str:
    """Windows başlangıcı için çalıştırılacak komutu döndürür."""
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    py_exe = Path(sys.executable).resolve()
    pythonw = py_exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else py_exe
    script = Path(__file__).resolve()
    return f'"{launcher}" "{script}"'


def set_windows_autostart(enabled: bool) -> bool:
    """HKCU Run kayıt defteri anahtarı üzerinden otomatik başlatmayı açar/kapatır."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, get_autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def create_single_instance_mutex() -> bool:
    """Uygulamanın aynı anda yalnızca bir kopyasının çalışmasını sağlar."""
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW(None, False, "KeepGoingWell_SingleInstance_Mutex")
    ERROR_ALREADY_EXISTS = 183
    return kernel32.GetLastError() != ERROR_ALREADY_EXISTS


def load_app_icon() -> QIcon:
    """Özel icon.ico dosyasını yükler; yoksa yedek simge üretir."""
    ico_path = get_resource_path("icon.ico")
    if ico_path.exists():
        icon = QIcon(str(ico_path))
        if not icon.isNull():
            return icon

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(QColor("#111111"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setBrush(QColor("#FFFFFF"))
    triangle = QPolygon([QPoint(25, 19), QPoint(25, 45), QPoint(47, 32)])
    painter.drawPolygon(triangle)
    painter.end()
    return QIcon(pixmap)


class GoalReminderApp:
    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.config, (open_keys, next_keys, prev_keys) = load_all_settings()
        self.lang = self.config.get("language", "TR")
        if self.lang not in UI_TEXT:
            self.lang = "TR"

        resolve_videos_dir(self.config)
        set_windows_autostart(bool(self.config.get("auto_start", True)))

        self.window = VideoWindow(
            width_percent=self.config["window_width_percent"],
            audio_enabled=bool(self.config.get("audio_enabled", True)),
            auto_close_seconds=float(self.config.get("auto_close_seconds", 0) or 0),
            language=self.lang,
            on_video_changed=self._on_video_changed,
        )

        self.hook = GlobalKeyboardHook(
            is_window_open_fn=self.window.isVisible,
            open_keys=open_keys,
            next_keys=next_keys,
            prev_keys=prev_keys,
        )
        self.hook.open_requested.connect(self.open_video_window)
        self.hook.next_requested.connect(self.window.next_video)
        self.hook.prev_requested.connect(self.window.prev_video)

        if not self.hook.install():
            txt = UI_TEXT[self.lang]
            QMessageBox.critical(None, txt["hook_err_title"], txt["hook_err_body"])
            sys.exit(1)

        self._setup_tray()

    def _setup_tray(self) -> None:
        app_icon = load_app_icon()
        self.app.setWindowIcon(app_icon)
        self.tray = QSystemTrayIcon(app_icon, self.app)

        menu = QMenu()

        self.open_action = QAction(menu)
        self.open_action.triggered.connect(self.open_video_window)
        menu.addAction(self.open_action)

        self.folder_action = QAction(menu)
        self.folder_action.triggered.connect(self._open_videos_folder)
        menu.addAction(self.folder_action)

        self.settings_action = QAction(menu)
        self.settings_action.triggered.connect(self._open_settings_file)
        menu.addAction(self.settings_action)

        self.reload_action = QAction(menu)
        self.reload_action.triggered.connect(self._reload_settings)
        menu.addAction(self.reload_action)

        menu.addSeparator()

        self.audio_action = QAction(menu)
        self.audio_action.setCheckable(True)
        self.audio_action.triggered.connect(self._toggle_audio)
        menu.addAction(self.audio_action)

        self.shuffle_action = QAction(menu)
        self.shuffle_action.setCheckable(True)
        self.shuffle_action.triggered.connect(self._toggle_shuffle)
        menu.addAction(self.shuffle_action)

        self.autostart_action = QAction(menu)
        self.autostart_action.setCheckable(True)
        self.autostart_action.triggered.connect(self._toggle_autostart)
        menu.addAction(self.autostart_action)

        self.lang_menu = QMenu(menu)
        self.lang_tr_action = QAction("Türkçe", self.lang_menu)
        self.lang_tr_action.setCheckable(True)
        self.lang_tr_action.triggered.connect(lambda: self._set_language("TR"))
        self.lang_menu.addAction(self.lang_tr_action)

        self.lang_en_action = QAction("English", self.lang_menu)
        self.lang_en_action.setCheckable(True)
        self.lang_en_action.triggered.connect(lambda: self._set_language("EN"))
        self.lang_menu.addAction(self.lang_en_action)
        menu.addMenu(self.lang_menu)

        menu.addSeparator()

        self.quit_action = QAction(menu)
        self.quit_action.triggered.connect(self.quit)
        menu.addAction(self.quit_action)

        self.tray.setContextMenu(menu)
        self._apply_tray_texts()
        self.tray.show()

    def _apply_tray_texts(self) -> None:
        txt = UI_TEXT[self.lang]
        self.tray.setToolTip(txt["tooltip"])
        self.open_action.setText(txt["open_video"])
        self.folder_action.setText(txt["open_folder"])
        self.settings_action.setText(txt["edit_settings"])
        self.reload_action.setText(txt["reload_settings"])
        self.audio_action.setText(txt["audio"])
        self.shuffle_action.setText(txt["shuffle"])
        self.autostart_action.setText(txt["autostart"])
        self.lang_menu.setTitle(txt["language_menu"])
        self.quit_action.setText(txt["quit"])

        self.audio_action.setChecked(bool(self.config.get("audio_enabled", True)))
        self.shuffle_action.setChecked(bool(self.config.get("shuffle", False)))
        self.autostart_action.setChecked(bool(self.config.get("auto_start", True)))
        self.lang_tr_action.setChecked(self.lang == "TR")
        self.lang_en_action.setChecked(self.lang == "EN")

    def _set_language(self, lang: str) -> None:
        self.lang = lang if lang in UI_TEXT else "TR"
        self.config["language"] = self.lang
        update_setting_in_file("DIL", self.lang, alt_key="LANGUAGE")
        self._apply_tray_texts()
        self.window.apply_settings(
            width_percent=self.config["window_width_percent"],
            audio_enabled=bool(self.config.get("audio_enabled", True)),
            auto_close_seconds=float(self.config.get("auto_close_seconds", 0) or 0),
            language=self.lang,
        )

    def _toggle_audio(self, checked: bool) -> None:
        self.config["audio_enabled"] = checked
        val = ("EVET" if checked else "HAYIR") if self.lang == "TR" else ("YES" if checked else "NO")
        update_setting_in_file("SES_ACIK", val, alt_key="AUDIO_ENABLED")
        self.window.apply_settings(
            width_percent=self.config["window_width_percent"],
            audio_enabled=checked,
            auto_close_seconds=float(self.config.get("auto_close_seconds", 0) or 0),
            language=self.lang,
        )

    def _toggle_shuffle(self, checked: bool) -> None:
        self.config["shuffle"] = checked
        val = ("EVET" if checked else "HAYIR") if self.lang == "TR" else ("YES" if checked else "NO")
        update_setting_in_file("RASTGELE_SIRA", val, alt_key="SHUFFLE")

    def _toggle_autostart(self, checked: bool) -> None:
        self.config["auto_start"] = checked
        val = ("EVET" if checked else "HAYIR") if self.lang == "TR" else ("YES" if checked else "NO")
        update_setting_in_file("WINDOWS_ILE_BASLAT", val, alt_key="AUTO_START")
        set_windows_autostart(checked)

    def _open_videos_folder(self) -> None:
        config, _ = load_all_settings()
        videos_dir = resolve_videos_dir(config)
        os.startfile(str(videos_dir))

    def _open_settings_file(self) -> None:
        load_all_settings()
        os.startfile(str(get_settings_path()))

    def _reload_settings(self) -> None:
        self.config, (open_keys, next_keys, prev_keys) = load_all_settings()
        self.lang = self.config.get("language", "TR")
        if self.lang not in UI_TEXT:
            self.lang = "TR"

        audio_on = bool(self.config.get("audio_enabled", True))
        autostart_on = bool(self.config.get("auto_start", True))

        self._apply_tray_texts()
        set_windows_autostart(autostart_on)
        self.window.apply_settings(
            width_percent=self.config["window_width_percent"],
            audio_enabled=audio_on,
            auto_close_seconds=float(self.config.get("auto_close_seconds", 0) or 0),
            language=self.lang,
        )
        self.hook.update_shortcuts(open_keys, next_keys, prev_keys)

    def _on_video_changed(self, filename: str) -> None:
        if self.config.get("resume_last_video", False):
            save_last_video(filename)

    def open_video_window(self) -> None:
        if self.window.isVisible():
            return

        self._reload_settings()
        videos_dir = resolve_videos_dir(self.config)
        playlist = scan_videos(videos_dir)

        start_index = 0
        if playlist:
            if self.config.get("shuffle", False):
                random.shuffle(playlist)
            elif self.config.get("resume_last_video", False):
                last_name = load_last_video()
                for idx, path in enumerate(playlist):
                    if path.name == last_name:
                        start_index = idx
                        break

        self.window.open_playlist(playlist, start_index=start_index)

    def quit(self) -> None:
        self.hook.uninstall()
        self.window.close_window()
        self.tray.hide()
        self.app.quit()


def main() -> None:
    if not create_single_instance_mutex():
        sys.exit(0)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    controller = GoalReminderApp(app)
    app.aboutToQuit.connect(controller.hook.uninstall)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
