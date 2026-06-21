"""WorkspacePanel — 右侧工作区面板，操作引导 + 角色卡片 + 配音工作流编排。"""

import json
import os

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from UI.Ui_Workspace import Ui_WorkspacePanel
from UI.SubWidgets.Ui_DubbingCharactersEditor import Ui_DubbingCharactersEditor
from UI.SubWidgets.Ui_CompleteAudioProcessing import Ui_CompleteAudioProcessing
from Scripts.Skills.Dubbing import DubbingController

# 操作引导文字
GUIDE_HTML = """
<div style="padding:12px 8px;">
  <p style="font-size:14px; font-weight:bold; color:#555; margin:0 0 10px 0;">
    小说配音工作流
  </p>
  <p style="font-size:12px; color:#666; margin:4px 0; line-height:1.6;">
    1. 文本配音：分析角色，生成配音脚本，分段生成音频文件并最终合成
  </p>
  <p style="font-size:12px; color:#999; margin:4px 0; line-height:1.6;">
    2. 文本创作：
  </p>
</div>
"""


class _DubbingCharactersEditor(QFrame, Ui_DubbingCharactersEditor):
    """解耦的角色卡片编辑器，可独立嵌入工作区。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)


class _AudioCard(QFrame):
    """单个完整音频卡片：文件名 + 播放/暂停 + 进度条 + 时间。"""

    def __init__(self, audio_path: str, player: QMediaPlayer, parent=None):
        super().__init__(parent)
        self._path = os.path.normcase(os.path.normpath(audio_path))
        self._player = player
        self._duration_ms = 0

        self.setStyleSheet(
            "QFrame { background: #fafafa; border: 1px solid #e0e0e0; "
            "border-radius: 4px; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)

        # ---- 第一行：文件名 + 播放/暂停按钮 ----
        row1 = QHBoxLayout()
        name = QLabel(f"🎵 {os.path.basename(audio_path)}")
        name.setStyleSheet("font-size: 12px; color: #333; border: none;")
        row1.addWidget(name, stretch=1)

        self._play_btn = QPushButton("▶")
        self._play_btn.setFixedSize(28, 28)
        self._play_btn.setCursor(Qt.PointingHandCursor)
        self._play_btn.setStyleSheet(
            "QPushButton { font-size: 14px; padding: 0; "
            "background: #e8f5e9; border: 1px solid #81c784; "
            "color: #2e7d32; border-radius: 14px; }"
            "QPushButton:hover { background: #c8e6c9; }"
            "QPushButton:pressed { background: #a5d6a7; }")
        self._play_btn.clicked.connect(self._toggle_play)
        row1.addWidget(self._play_btn)
        layout.addLayout(row1)

        # ---- 第二行：进度条 + 时间 ----
        row2 = QHBoxLayout()
        row2.setSpacing(6)

        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(0, 0)
        self._slider.setValue(0)
        self._slider.setCursor(Qt.PointingHandCursor)
        self._slider.sliderPressed.connect(self._on_slider_pressed)
        self._slider.sliderReleased.connect(self._on_slider_released)
        self._slider.sliderMoved.connect(self._on_slider_moved)
        self._slider.setStyleSheet(
            "QSlider::groove:horizontal {"
            "  height: 4px; background: #e0e0e0; border-radius: 2px; }"
            "QSlider::handle:horizontal {"
            "  width: 12px; height: 12px; margin: -4px 0;"
            "  background: #4caf50; border-radius: 6px; }"
            "QSlider::sub-page:horizontal {"
            "  background: #81c784; border-radius: 2px; }")
        row2.addWidget(self._slider, stretch=1)

        self._time_label = QLabel("00:00 / 00:00")
        self._time_label.setFixedWidth(110)
        self._time_label.setStyleSheet(
            "font-size: 10px; color: #888; border: none;")
        self._time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row2.addWidget(self._time_label)
        layout.addLayout(row2)

        # 监听播放器信号
        self._player.positionChanged.connect(self._on_position_changed)
        self._player.durationChanged.connect(self._on_duration_changed)
        self._player.playbackStateChanged.connect(self._on_state_changed)

    def _current_matches(self) -> bool:
        """当前播放器音源是否为本卡片对应的文件。"""
        if not self._player.source().isValid():
            return False
        src = os.path.normcase(os.path.normpath(
            self._player.source().toLocalFile()))
        return src == self._path

    @property
    def path(self) -> str:
        return self._path

    def stop(self) -> None:
        """外部调用：停止此卡片关联的播放。"""
        self._play_btn.setText("▶")
        self._slider.setValue(0)
        self._time_label.setText("00:00 / 00:00")

    # ---- 内部 ----

    def _toggle_play(self) -> None:
        """播放/暂停切换。"""
        from PySide6.QtMultimedia import QMediaPlayer as QMP
        state = self._player.playbackState()
        if self._current_matches() and state == QMP.PlayingState:
            self._player.pause()
        elif self._current_matches() and state == QMP.PausedState:
            self._player.play()
        else:
            self._player.setSource(QUrl.fromLocalFile(self._path))
            self._player.play()

    def _on_state_changed(self, state) -> None:
        """播放状态变化 → 更新按钮图标。"""
        if not self._current_matches():
            return
        from PySide6.QtMultimedia import QMediaPlayer as QMP
        if state == QMP.PlayingState:
            self._play_btn.setText("⏸")
        elif state == QMP.PausedState:
            self._play_btn.setText("▶")
        else:  # StoppedState
            self._play_btn.setText("▶")

    def _on_position_changed(self, pos_ms: int) -> None:
        if not self._current_matches():
            return
        if not self._slider.isSliderDown():
            self._slider.blockSignals(True)
            self._slider.setValue(pos_ms)
            self._slider.blockSignals(False)
        self._update_time_label()

    def _on_duration_changed(self, dur_ms: int) -> None:
        if not self._current_matches():
            return
        self._duration_ms = dur_ms
        if dur_ms > 0:
            self._slider.setRange(0, dur_ms)
        self._update_time_label()

    def _on_slider_pressed(self) -> None:
        pass

    def _on_slider_released(self) -> None:
        self._player.setPosition(self._slider.value())

    def _on_slider_moved(self, val: int) -> None:
        self._player.setPosition(val)

    def _update_time_label(self) -> None:
        pos = self._player.position() if self._current_matches() else 0
        dur = self._player.duration() if self._current_matches() else self._duration_ms
        if dur <= 0:
            dur = self._duration_ms
        self._time_label.setText(
            f"{_fmt_ms(pos)} / {_fmt_ms(dur)}")


def _fmt_ms(ms: int) -> str:
    if ms <= 0:
        return "00:00"
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


class _CompleteAudioProcessingWidget(QFrame, Ui_CompleteAudioProcessing):
    """完整音频列表：扫描 DubbingScripts 目录下已合成的完整音频。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self._player: QMediaPlayer | None = None
        self._audio_out: QAudioOutput | None = None
        self._cards: list[_AudioCard] = []

    def refresh(self, project_dir: str) -> None:
        """扫描项目 DubbingScripts/ 下所有配音脚本的 audio 字段。"""
        _clear_layout(self.audioList)
        self._cards.clear()
        if not project_dir:
            self.hide()
            return
        scripts_dir = os.path.join(project_dir, "DubbingScripts")
        if not os.path.isdir(scripts_dir):
            self.hide()
            return

        if self._player is None:
            self._player = QMediaPlayer(self)
            self._audio_out = QAudioOutput(self)
            self._player.setAudioOutput(self._audio_out)

        # 停止当前播放
        self._player.stop()

        found = 0
        for fname in sorted(os.listdir(scripts_dir)):
            if not fname.endswith("-Dubbing.json"):
                continue
            path = os.path.join(scripts_dir, fname)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue
            audio = data.get("audio", "")
            if not audio or not os.path.isfile(audio):
                continue

            card = _AudioCard(audio, self._player)
            self._cards.append(card)
            self.audioList.addWidget(card)
            found += 1

        self.setVisible(found > 0)


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.layout():
            _clear_layout(item.layout())
        if item.widget():
            item.widget().deleteLater()


class WorkspacePanel(QWidget, Ui_WorkspacePanel):
    """右侧 Workspace 标签页。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)

        # 用解耦的 DubbingCharactersEditor 替换内联 characterScroll
        self.characterEditor = _DubbingCharactersEditor()
        self.workspaceLayout.replaceWidget(
            self.characterScroll, self.characterEditor)
        self.characterScroll.deleteLater()
        self.characterLayout = self.characterEditor.characterLayout

        self.currentFileLabel.hide()  # 已被 characterEditor.headerLabel 替代
        self.characterEditor.hide()   # 初始隐藏，配音触发时才显示
        self.characterLayout.setSpacing(2)
        self.workspaceLayout.addStretch()

        # 引导文字
        self._guide = QLabel(GUIDE_HTML)
        self._guide.setWordWrap(True)
        self.workspaceLayout.insertWidget(0, self._guide)

        self._ai = None
        self._log = None
        self._contentspace = None
        self._status_base: str = ""

        # 动画
        self._dot_timer = QTimer(self)
        self._dot_timer.timeout.connect(self._animate_dots)
        self._dot_count: int = 0

        # 完整音频处理区
        self.audioProcessingWidget = _CompleteAudioProcessingWidget()
        self.audioProcessingWidget.hide()
        self.workspaceLayout.insertWidget(
            self.workspaceLayout.indexOf(self.workspacePlaceholder),
            self.audioProcessingWidget)

        # 配音控制器（使用替换后的 editor 的 characterLayout）
        self._dubbing = DubbingController(self.characterLayout, parent=self)
        self._dubbing.character_mgr.set_editor_widget(self.characterEditor)
        self._wire_dubbing()

    # ===================================================================
    #  配音控制器信号接线
    # ===================================================================

    def _wire_dubbing(self) -> None:
        d = self._dubbing
        d.status_changed.connect(self._on_status_changed)
        d.busy_changed.connect(self._on_dubbing_busy)
        d.characters_loaded.connect(self._on_characters_loaded)
        d.ai_selecting_changed.connect(self._on_ai_selecting_changed)
        d.filter_changed.connect(self._on_filter_changed)
        d.tts_finished.connect(self._on_tts_refresh)
        d.dubbing_script_ready.connect(self._on_dubbing_script_ready)

    def bind(self, ai_assistant, log_panel, contentspace) -> None:
        self._ai = ai_assistant
        self._log = log_panel
        self._contentspace = contentspace

        self._dubbing.bind(ai_assistant, contentspace)
        if log_panel:
            self._dubbing.log_info.connect(log_panel.info)
            self._dubbing.log_success.connect(log_panel.success)
            self._dubbing.log_error.connect(log_panel.error)

    # ===================================================================
    #  信号响应
    # ===================================================================

    def _on_status_changed(self, text: str) -> None:
        self._status_base = text
        if self._dot_timer.isActive():
            self._animate_dots()
        else:
            self.characterEditor.headerLabel.setText(text)

    def _on_dubbing_busy(self, busy: bool) -> None:
        if self._contentspace:
            self._contentspace.btnDubbing.setEnabled(not busy)
        if busy:
            self._guide.hide()
            self._dot_count = 0
            self._dot_timer.start(400)
            self._animate_dots()
        else:
            self._dot_timer.stop()
            # 恢复无点号的基础文本
            if self._status_base:
                self.characterEditor.headerLabel.setText(self._status_base)

    def _on_characters_loaded(self, count: int, json_path: str) -> None:
        self._guide.hide()
        self.workspacePlaceholder.hide()
        self.characterEditor.headerLabel.setText("角色配置文件: Characters.json")
        self.characterEditor.show()

    def show_dubbing_workspace(self) -> None:
        """显示角色音色配置 + 完整音频区域（点击文字配音/预加载时调用）。"""
        self._guide.hide()
        if self._dubbing._project_dir:
            self.audioProcessingWidget.refresh(self._dubbing._project_dir)
        self.characterEditor.show()

    def _on_ai_selecting_changed(self, selecting: bool) -> None:
        if selecting:
            self._dot_count = 0
            self._dot_timer.start(400)
            self._animate_dots()
        else:
            self._dot_timer.stop()
            self.characterEditor.headerLabel.setText("角色配置文件: Characters.json")

    def _on_filter_changed(self) -> None:
        """角色筛选变更 → 同步刷新内容区的配音脚本卡片。"""
        if self._contentspace:
            self._contentspace.refresh_script_view()

    def _on_dubbing_script_ready(self, script_path: str, _file_path: str) -> None:
        """配音脚本生成完成 → 内容区自动切换到 DubbingView。"""
        if self._contentspace:
            self._contentspace.show_dubbing_script(script_path)

    def _on_tts_refresh(self) -> None:
        """TTS 配音生成结束 → 刷新 DubbingView + 完整音频列表。"""
        if self._contentspace:
            self._contentspace.refresh_script_view()
        self.audioProcessingWidget.refresh(self._dubbing._project_dir)

    # ===================================================================
    #  动画
    # ===================================================================

    def _animate_dots(self) -> None:
        self._dot_count = (self._dot_count + 1) % 5
        dots = "." * (self._dot_count + 1)
        if self._dubbing.is_ai_selecting():
            self.characterEditor.headerLabel.setText(f"角色配置文件: Characters.json — AI配音选择中{dots}")
        elif self._status_base:
            self.characterEditor.headerLabel.setText(f"{self._status_base}{dots}")

    # ===================================================================
    #  公开 API
    # ===================================================================

    def set_project_dir(self, path: str) -> None:
        self._dubbing.set_project_dir(path)
        # 完整音频区域只在 TTS 生成完成后才显示，不在切换项目时刷新

    def set_current_file(self, path: str) -> None:
        pass

    def clear_file(self) -> None:
        pass

    def start_dubbing(self, file_path: str, project_dir: str) -> None:
        self._dubbing.start_dubbing(file_path, project_dir)

    def enqueue_dubbing(self, file_path: str, project_dir: str) -> None:
        self._dubbing.enqueue_dubbing(file_path, project_dir)

    def process_dubbing_queue(self) -> None:
        self._dubbing.process_dubbing_queue()

    def generate_single_dubbing(self, script_path: str, project_dir: str) -> None:
        """为单个配音脚本生成 TTS 音频。"""
        self._dubbing.generate_single_dubbing(script_path, project_dir)

    def regenerate_segment(self, script_path: str, seg_id: int, project_dir: str) -> None:
        """为单个配音分段重新生成 TTS 音频。"""
        self._dubbing.regenerate_segment(script_path, seg_id, project_dir)

    def start_tts(self, project_dir: str) -> None:
        """启动批量 TTS 配音生成（由文件树右键菜单触发）。"""
        self._dubbing.generate_dubbing(project_dir)

    def tick(self) -> None:
        pass

