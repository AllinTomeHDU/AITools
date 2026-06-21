"""
MediaViewer — 媒体播放视图：视频/音频内嵌播放器。
"""

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QVBoxLayout, QWidget

from UI.Viewer.Ui_MediaView import Ui_MediaViewer


def _format_time(ms: int) -> str:
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


class MediaViewer(QWidget, Ui_MediaViewer):
    """媒体播放视图：内嵌视频/音频播放器 + 控制栏。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._media_path: str = ""

        # 视频控件
        self._video_widget = QVideoWidget()
        vlayout = QVBoxLayout(self.videoContainer)
        vlayout.setContentsMargins(0, 0, 0, 0)
        vlayout.addWidget(self._video_widget)

        # 播放器
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._player.setVideoOutput(self._video_widget)
        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)

        # 信号
        self.btnPlay.clicked.connect(self._toggle_play)
        self.positionSlider.sliderMoved.connect(self._player.setPosition)
        self.btnSystemPlayer.clicked.connect(self._launch_system)

    def open_file(self, path: str) -> None:
        self._media_path = path
        self.mediaLabel.setText(Path(path).name)
        self._player.setSource(QUrl.fromLocalFile(path))
        self._player.play()
        self.btnPlay.setText("⏸")

    def pause(self) -> None:
        self._player.pause()

    def _toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
            self.btnPlay.setText("▶")
        else:
            self._player.play()
            self.btnPlay.setText("⏸")

    def _on_position(self, pos: int) -> None:
        if not self.positionSlider.isSliderDown():
            self.positionSlider.setValue(pos)
        self.timeLabel.setText(f"{_format_time(pos)} / {_format_time(self._player.duration())}")

    def _on_duration(self, dur: int) -> None:
        self.positionSlider.setRange(0, dur)

    def _launch_system(self) -> None:
        if not self._media_path:
            return
        try:
            if sys.platform == "win32":
                os.startfile(self._media_path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", self._media_path])
            else:
                subprocess.Popen(["xdg-open", self._media_path])
        except Exception:
            pass
