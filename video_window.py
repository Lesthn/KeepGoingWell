from pathlib import Path
from typing import Callable, List, Optional

from PySide6.QtCore import Qt, QTimer, QUrl, QSize
from PySide6.QtGui import QImage, QMouseEvent, QPainter
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoFrame, QVideoSink
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

SUPPORTED_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov", ".avi"}

MESSAGES = {
    "TR": {
        "no_video_title": "Video Bulunamadı",
        "no_video_body": (
            "videos klasöründe oynatılacak video dosyası yok.\n"
            "Desteklenen formatlar: mp4, mkv, webm, mov, avi"
        ),
        "play_error_title": "Video Oynatma Hatası",
        "unknown_file": "Bilinmeyen dosya",
        "play_error_body": "'{name}' dosyası oynatılamadı.\nDetay: {detail}",
        "play_error_default_detail": "Desteklenmeyen veya bozuk dosya.",
    },
    "EN": {
        "no_video_title": "No Videos Found",
        "no_video_body": (
            "No playable video files found in the videos folder.\n"
            "Supported formats: mp4, mkv, webm, mov, avi"
        ),
        "play_error_title": "Playback Error",
        "unknown_file": "Unknown file",
        "play_error_body": "Could not play '{name}'.\nDetails: {detail}",
        "play_error_default_detail": "Unsupported or corrupted file.",
    },
}


def scan_videos(videos_dir: Path) -> List[Path]:
    """Klasördeki desteklenen video dosyalarını alfabetik sırada döndürür."""
    if not videos_dir.exists() or not videos_dir.is_dir():
        return []
    files = [
        p for p in videos_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    return sorted(files, key=lambda p: p.name.lower())


class VideoWindow(QWidget):
    """
    Çerçevesiz, her zaman üstte, kontrolsüz, tek tıkla kapanan ve
    kare tabanlı çizimle siyah ekran olmadan geçiş yapan video penceresi.
    """

    def __init__(
        self,
        width_percent: float = 40.0,
        audio_enabled: bool = True,
        auto_close_seconds: float = 0.0,
        language: str = "TR",
        on_video_changed: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(None)

        self._width_percent = width_percent
        self._audio_enabled = audio_enabled
        self._auto_close_seconds = max(0.0, float(auto_close_seconds))
        self._language = language if language in MESSAGES else "TR"
        self._on_video_changed = on_video_changed

        self._playlist: List[Path] = []
        self._current_index: int = 0
        self._current_image: Optional[QImage] = None
        self._pending_resize: bool = False
        self._last_video_size: QSize = QSize()

        self._auto_close_timer = QTimer(self)
        self._auto_close_timer.setSingleShot(True)
        self._auto_close_timer.timeout.connect(self.close_window)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setStyleSheet("background-color: black;")

        self._audio_output = QAudioOutput(self)
        self._audio_output.setMuted(not self._audio_enabled)
        self._audio_output.setVolume(1.0 if self._audio_enabled else 0.0)

        self._video_sink = QVideoSink(self)
        self._video_sink.videoFrameChanged.connect(self._on_frame_changed)

        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(self._audio_output)
        self._player.setVideoSink(self._video_sink)
        self._player.setLoops(QMediaPlayer.Loops.Infinite)
        self._player.errorOccurred.connect(self._on_player_error)

    def apply_settings(
        self,
        width_percent: float,
        audio_enabled: bool,
        auto_close_seconds: float = 0.0,
        language: str = "TR",
    ) -> None:
        self._width_percent = width_percent
        self._audio_enabled = audio_enabled
        self._auto_close_seconds = max(0.0, float(auto_close_seconds))
        self._language = language if language in MESSAGES else "TR"
        self._audio_output.setMuted(not audio_enabled)
        self._audio_output.setVolume(1.0 if audio_enabled else 0.0)

    def open_playlist(self, playlist: List[Path], start_index: int = 0) -> None:
        """Verilen oynatma listesini açar ve otomatik oynatmaya başlar."""
        if not playlist:
            txt = MESSAGES[self._language]
            self._show_error(txt["no_video_title"], txt["no_video_body"])
            return

        self._playlist = playlist
        self._current_index = max(0, min(start_index, len(playlist) - 1))
        self._current_image = None
        self._last_video_size = QSize()

        self._resize_and_center(16, 9)
        self._play_current()
        self.show()

        self._auto_close_timer.stop()
        if self._auto_close_seconds > 0:
            self._auto_close_timer.start(int(self._auto_close_seconds * 1000))

    def next_video(self) -> None:
        """Listedeki sonraki videoya geçer (tek video varsa işlem yapmaz)."""
        if not self.isVisible() or len(self._playlist) <= 1:
            return
        self._current_index = (self._current_index + 1) % len(self._playlist)
        self._play_current()

    def prev_video(self) -> None:
        """Listedeki önceki videoya geçer (tek video varsa işlem yapmaz)."""
        if not self.isVisible() or len(self._playlist) <= 1:
            return
        self._current_index = (self._current_index - 1) % len(self._playlist)
        self._play_current()

    def close_window(self) -> None:
        """Oynatmayı durdurur, kaynakları serbest bırakır ve pencereyi gizler."""
        self._auto_close_timer.stop()
        self._player.stop()
        self._player.setSource(QUrl())
        self._current_image = None
        self._last_video_size = QSize()
        self._pending_resize = False
        self.hide()

    def _play_current(self) -> None:
        video_path = self._playlist[self._current_index]
        self._pending_resize = True
        self._player.setSource(QUrl.fromLocalFile(str(video_path)))
        self._player.play()
        if self._on_video_changed is not None:
            self._on_video_changed(video_path.name)

    def _on_frame_changed(self, frame: QVideoFrame) -> None:
        if not frame.isValid():
            return

        image = frame.toImage()
        if image.isNull():
            return

        frame_size = image.size()
        if self._pending_resize or frame_size != self._last_video_size:
            self._pending_resize = False
            self._last_video_size = frame_size
            self._resize_and_center(frame_size.width(), frame_size.height())

        self._current_image = image
        self.update()

    def _resize_and_center(self, vid_w: int, vid_h: int) -> None:
        if vid_w <= 0 or vid_h <= 0:
            return

        screen = QApplication.primaryScreen()
        if screen is None:
            return

        geo = screen.availableGeometry()
        target_w = int(geo.width() * (self._width_percent / 100.0))
        target_h = int(target_w * (vid_h / vid_w))

        if target_h > geo.height():
            target_h = geo.height()
            target_w = int(target_h * (vid_w / vid_h))
        if target_w > geo.width():
            target_w = geo.width()
            target_h = int(target_w * (vid_h / vid_w))

        x = geo.x() + (geo.width() - target_w) // 2
        y = geo.y() + (geo.height() - target_h) // 2
        self.setGeometry(x, y, target_w, target_h)

    def _on_player_error(self, _error: QMediaPlayer.Error, error_string: str) -> None:
        txt = MESSAGES[self._language]
        current_name = (
            self._playlist[self._current_index].name
            if self._playlist and 0 <= self._current_index < len(self._playlist)
            else txt["unknown_file"]
        )
        self.close_window()
        self._show_error(
            txt["play_error_title"],
            txt["play_error_body"].format(
                name=current_name,
                detail=error_string or txt["play_error_default_detail"],
            ),
        )

    def _show_error(self, title: str, message: str) -> None:
        msg = QMessageBox(QMessageBox.Icon.Warning, title, message, QMessageBox.StandardButton.Ok)
        msg.setWindowFlags(msg.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        msg.exec()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        if self._current_image is not None:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.drawImage(self.rect(), self._current_image)
        else:
            painter.fillRect(self.rect(), Qt.GlobalColor.black)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.close_window()
        event.accept()
