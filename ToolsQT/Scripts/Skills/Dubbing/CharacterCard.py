"""
CharacterCard — 角色配音卡片 + 配音管理。

CharacterCard: 单个角色卡片（QFrame + Ui_CharacterDubbingCard）
CharacterCardManager: 管理卡片生命周期、音频预览、AI 选音、TTS 生成
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path

from typing import Callable

from PySide6.QtCore import QObject, Qt, Signal, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from UI.Dynamic.Ui_CharacterCard import Ui_CharacterDubbingCard
from .TTSClient import TTSClient
from Scripts.Extention.JsonUtils import atomic_write_json

# ---- 路径常量 ----------------------------------------------------------
_TOOLSQT_ROOT = Path(__file__).parent.parent.parent.parent


class _FilterPopup(QFrame):
    """自定义筛选弹窗：QCheckBox 列表，勾选不关闭，可连续多选。

    点击筛选按钮切换显示/隐藏，点击弹窗外部自动关闭（Qt.Popup 行为）。
    """

    toggled = Signal(str, bool, str)  # (角色名, 启用状态, Characters.json 路径)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(1)
        self.setStyleSheet(
            "QFrame { background: #f8f8f8; border: 1px solid #ddd; border-radius: 4px; }"
        )
        self._checks: list[tuple[str, QCheckBox]] = []

    def build(self, chars: list[dict], json_path: str) -> None:
        """根据角色列表构建 checkbox。"""
        # 清除旧的
        for _, cb in self._checks:
            cb.deleteLater()
        self._checks.clear()
        while self._layout.count():
            self._layout.takeAt(0)

        for char in chars:
            name = char.get("name", "?")
            enabled = char.get("enable", True)
            cb = QCheckBox(name)
            cb.setChecked(enabled)
            cb.setStyleSheet(
                "QCheckBox { font-size: 12px; color: #333; padding: 3px 8px; }"
                "QCheckBox:hover { background: #e3f2fd; }"
            )
            cb.toggled.connect(
                lambda checked, n=name, p=json_path: self.toggled.emit(n, checked, p)
            )
            self._layout.addWidget(cb)
            self._checks.append((name, cb))
        self.adjustSize()


# =========================================================================
#  按钮样式
# =========================================================================

def _btn_style(bg: str, border: str, color: str = "#333",
               hover_bg: str = "", press_bg: str = "") -> str:
    hb = hover_bg or bg
    pb = press_bg or bg
    return (
        f"QPushButton {{"
        f"  font-size: 11px; padding: 0; color: {color}; "
        f"  background: {bg}; border: 1px solid {border}; border-radius: 3px; "
        f"}}"
        f"QPushButton:hover {{ background: {hb}; }}"
        f"QPushButton:pressed {{ background: {pb}; }}"
        f"QToolTip {{ color: #555; background: #f0f0f0; border: none; }}"
    )


_BTN_PREVIEW_ENABLED = _btn_style("#e8f5e9", "#81c784", color="#2e7d32",
                                   hover_bg="#c8e6c9", press_bg="#a5d6a7")
_BTN_PREVIEW_DISABLED = (
    "QPushButton { font-size: 11px; padding: 0; color: #bbb; "
    "background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 3px; }"
)
_BTN_PICK_CHANGED = _btn_style("#e3f2fd", "#64b5f6", color="#1565c0",
                                hover_bg="#bbdefb", press_bg="#90caf9")
_BTN_PICK_DEFAULT = _btn_style("#fff3e0", "#ffb74d", color="#e65100",
                                hover_bg="#ffe0b2", press_bg="#ffcc80")
_BTN_AI_DUB = _btn_style("#f3e5f5", "#ce93d8", color="#6a1b9a",
                          hover_bg="#e1bee7", press_bg="#ce93d8")


# =========================================================================
#  CharacterCard — 单个角色卡片
# =========================================================================

class CharacterCard(QFrame, Ui_CharacterDubbingCard):
    """单个角色配音卡片。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.setStyleSheet(
            "QFrame { background: palette(base); border: 1px solid palette(mid); "
            "border-radius: 3px; }"
        )

        self.char_id: int = -1
        self.json_path: str = ""
        self.audio_path: str = ""
        self.voice: str = ""

        # 回调（由 CharacterCardManager 设置）
        self._on_preview: callable = lambda card: None
        self._on_pick_audio: callable = lambda card: None
        self._on_ai_select: callable = lambda card: None

        # 连接按钮信号到回调
        self.previewBtn.clicked.connect(lambda: self._on_preview(self))
        self.pickAudioBtn.clicked.connect(lambda: self._on_pick_audio(self))
        self.aiDubbingBtn.clicked.connect(lambda: self._on_ai_select(self))

    def populate(self, char: dict, json_path: str) -> None:
        """根据角色数据填充卡片内容。"""
        self.char_id = char.get("id", -1)
        self.json_path = json_path
        self.audio_path = char.get("reference_audio", "")
        self.voice = char.get("voice_speculation", "")
        name = char.get("name", "?")
        desc = char.get("description", "")
        color = char.get("color", "")

        # 角色颜色背景（旁白浅灰）
        if color and color != "transparent":
            self._style_enabled = (
                f"QFrame {{ background: {color}; "
                "border: 1px solid rgba(0,0,0,0.08); border-radius: 3px; }"
            )
        else:
            self._style_enabled = (
                "QFrame { background: palette(base); border: 1px solid palette(mid); "
                "border-radius: 3px; }"
            )
        self.setStyleSheet(self._style_enabled)

        # 第 1 行：角色名: 描述
        text = f"<b>{name}</b>：{desc}" if desc else f"<b>{name}</b>"
        self.charInfoLabel.setText(text)

        # 第 2 行：音频状态 + 按钮样式
        self.update_audio(self.audio_path)

    def update_audio(self, audio_path: str) -> None:
        """更新音频状态标签和试听按钮。"""
        self.audio_path = audio_path
        has_audio = bool(audio_path)

        if has_audio:
            self.audioStatusLabel.setText(f"🎤 {os.path.basename(audio_path)}")
            self.previewBtn.setEnabled(True)
            self.previewBtn.setStyleSheet(_BTN_PREVIEW_ENABLED)
            self.pickAudioBtn.setText("更改参考音频")
            self.pickAudioBtn.setStyleSheet(_BTN_PICK_CHANGED)
        else:
            voice_text = f"🎤 {self.voice}" if self.voice else ""
            status = voice_text if voice_text else "未选音频"
            self.audioStatusLabel.setText(status)
            self.previewBtn.setEnabled(False)
            self.previewBtn.setStyleSheet(_BTN_PREVIEW_DISABLED)
            self.pickAudioBtn.setText("选择参考音频")
            self.pickAudioBtn.setStyleSheet(_BTN_PICK_DEFAULT)

        # AI 配音按钮始终使用统一样式
        self.aiDubbingBtn.setStyleSheet(_BTN_AI_DUB)

    def set_preview_playing(self, playing: bool) -> None:
        """切换试听按钮文字 ▶ / ⏹。"""
        self.previewBtn.setText("⏹" if playing else "▶")

    def set_enabled(self, enabled: bool) -> None:
        """启用/禁用卡片交互。"""
        self.setEnabled(enabled)
        if enabled:
            self.setStyleSheet(self._style_enabled)
            self.charInfoLabel.setStyleSheet("font-size: 14px; color: #444;")
            self.audioStatusLabel.setStyleSheet("color: #888; font-size: 12px;")
        else:
            self.setStyleSheet(
                "QFrame { background: #e8e8e8; border: 1px solid #ddd; "
                "border-radius: 3px; }"
            )
            self.charInfoLabel.setStyleSheet("font-size: 14px; color: #bbb;")
            self.audioStatusLabel.setStyleSheet("color: #ccc; font-size: 12px;")


# =========================================================================
#  CharacterCardManager — 角色卡片 + 配音管理
# =========================================================================

class CharacterCardManager(QObject):
    """管理所有角色卡片、音频预览、AI 选音、TTS 生成。"""

    log_info = Signal(str)
    log_success = Signal(str)
    log_error = Signal(str)
    ai_selecting_changed = Signal(bool)
    filter_changed = Signal()
    tts_finished = Signal()

    def __init__(self, character_layout, parent=None) -> None:
        super().__init__(parent)
        self._layout = character_layout  # QVBoxLayout（来自 Ui_Workspace）
        self._cards: list[CharacterCard] = []
        self._char_data: list[dict] = []  # 当前加载的角色数据
        self._generate_btn: QPushButton | None = None
        self._ai_audio_btn: QPushButton | None = None
        self._filter_btn: QPushButton | None = None
        self._filter_popup: _FilterPopup | None = None
        self._project_dir: str = ""

        # 外部依赖（通过 bind 注入）
        self._ai = None          # AIAssistant
        self._contentspace = None
        self._editor_widget: QWidget | None = None

        # AI 选音状态（单选 / 批量）
        self._ai_audio_char_id: int = -1
        self._ai_audio_json_path: str = ""
        self._ai_audio_voice: str = ""
        self._batch_audio_queue: list[dict] = []   # 批量待选角色
        self._batch_on_done: Callable[[], None] | None = None

        # 音频播放器（试听用）
        self._audio_player = QMediaPlayer()
        self._audio_out = QAudioOutput()
        self._audio_player.setAudioOutput(self._audio_out)
        self._previewing_card: CharacterCard | None = None
        self._audio_player.playbackStateChanged.connect(self._on_preview_state_changed)

        # TTS 客户端
        self._tts_running = False
        self._tts_client = TTSClient(self)
        self._tts_client.progress.connect(self._on_tts_progress)
        self._tts_client.audio_generated.connect(self._on_audio_generated)
        self._tts_client.finished.connect(self._on_tts_finished)

    # ------------------------------------------------------------------
    #  绑定外部依赖
    # ------------------------------------------------------------------

    def bind(self, ai, contentspace) -> None:
        self._ai = ai
        self._contentspace = contentspace

    def set_project_dir(self, path: str) -> None:
        self._project_dir = path

    def set_editor_widget(self, w: QWidget) -> None:
        self._editor_widget = w

    @property
    def char_data(self) -> list[dict]:
        """当前加载的角色数据列表（内存缓存，避免重复磁盘读取）。"""
        return self._char_data

    def get_char_colors(self) -> dict[str, str]:
        """角色名 → 颜色 映射。"""
        colors = {"旁白": "transparent"}
        for c in self._char_data:
            name = c.get("name", "")
            color = c.get("color", "")
            if name and color:
                colors[name] = color
        return colors

    def get_char_enabled(self) -> dict[str, bool]:
        """角色名 → 启用状态 映射。"""
        enabled = {}
        for c in self._char_data:
            name = c.get("name", "")
            if name:
                enabled[name] = c.get("enable", True)
        return enabled

    def get_char_audio_maps(self) -> tuple[dict[str, str], dict[str, str], set[str]]:
        """返回 (角色→参考音频, 角色→情绪音频, 禁用角色集)。"""
        audio_map: dict[str, str] = {}
        emo_map: dict[str, str] = {}
        disabled: set[str] = set()
        for c in self._char_data:
            name = c.get("name", "")
            if not name:
                continue
            ref = c.get("reference_audio", "")
            emo = c.get("emotion_audio", "")
            if ref:
                audio_map[name] = ref
            if emo:
                emo_map[name] = emo
            if not c.get("enable", True):
                disabled.add(name)
        return audio_map, emo_map, disabled

    # ------------------------------------------------------------------
    #  卡片生命周期
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """移除所有卡片、按钮、筛选菜单。"""
        for c in self._cards:
            c.deleteLater()
        self._cards.clear()
        self._char_data = []

        if self._filter_btn is not None:
            self._filter_btn.deleteLater()
            self._filter_btn = None
        if self._filter_popup is not None:
            self._filter_popup.deleteLater()
            self._filter_popup = None

        if self._generate_btn is not None:
            self._generate_btn.deleteLater()
            self._generate_btn = None

        if self._ai_audio_btn is not None:
            self._ai_audio_btn.deleteLater()
            self._ai_audio_btn = None

        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()

    def load_characters(self, json_path: str) -> int:
        """从 Characters.json 加载角色并构建卡片。返回卡片数量。"""
        self.clear()

        if not os.path.isfile(json_path):
            return 0

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self._char_data = data.get("characters", [])

        for char in self._char_data:
            enabled = char.get("enable", True)
            card = CharacterCard()
            card._on_preview = self._on_preview
            card._on_pick_audio = self._on_pick_audio
            card._on_ai_select = self._on_ai_select
            card.populate(char, json_path)
            card.set_enabled(enabled)
            self._cards.append(card)
            self._layout.addWidget(card)

        if self._cards:
            self._cards[-1].setProperty("_last", True)

        # ---- 筛选按钮 + 生成按钮（同行） ----
        btn_row = QWidget()
        btn_row_layout = QHBoxLayout(btn_row)
        btn_row_layout.setContentsMargins(0, 0, 0, 0)
        btn_row_layout.setSpacing(6)

        # 生成按钮（保留 TTS 运行中的取消状态，防止被 load_characters 重置）
        if self._tts_running:
            self._generate_btn = QPushButton("⏹ 取消生成")
            self._generate_btn.setStyleSheet(
                "QPushButton {"
                "  font-size: 13px; font-weight: bold; padding: 6px 0;"
                "  background: #e53935; color: #fff; border: none; border-radius: 4px;"
                "}"
                "QPushButton:hover { background: #c62828; }"
                "QPushButton:pressed { background: #b71c1c; }"
            )
        else:
            self._generate_btn = QPushButton("🎙 批量生成配音")
            self._generate_btn.setStyleSheet(
                "QPushButton {"
                "  font-size: 13px; font-weight: bold; padding: 6px 0;"
                "  background: #4fc3f7; color: #fff; border: none; border-radius: 4px;"
                "}"
                "QPushButton:hover { background: #29b6f6; }"
                "QPushButton:pressed { background: #0288d1; }"
            )
        self._generate_btn.setCursor(Qt.PointingHandCursor)
        self._generate_btn.clicked.connect(self._on_generate_dubbing)

        # AI 一键配音按钮
        self._ai_audio_btn = QPushButton("一键AI配音")
        self._ai_audio_btn.setStyleSheet(
            "QPushButton {"
            "  font-size: 12px; font-weight: bold; padding: 6px 0;"
            "  background: #f3e5f5; color: #6a1b9a; border: none; border-radius: 4px;"
            "}"
            "QPushButton:hover { background: #e1bee7; }"
            "QPushButton:pressed { background: #ce93d8; }"
        )
        self._ai_audio_btn.setCursor(Qt.PointingHandCursor)
        self._ai_audio_btn.clicked.connect(self._on_ai_audio_batch)

        # 筛选下拉（与菜单同宽，青蓝色背景 + hover / press 动效）
        self._filter_btn = QPushButton()
        self._filter_btn.setIcon(QIcon(str(_TOOLSQT_ROOT / "Assets" / "icons" / "筛选.png")))
        self._filter_btn.setFixedWidth(32)
        self._filter_btn.setStyleSheet(
            "QPushButton {"
            "  padding: 4px; background: #b3e5fc;"
            "  border: 1px solid #81d4fa; border-radius: 4px;"
            "}"
            "QPushButton:hover { background: #81d4fa; }"
            "QPushButton:pressed { background: #4fc3f7; }"
            "QPushButton::menu-indicator { image: none; }"
        )
        self._filter_btn.setCursor(Qt.PointingHandCursor)
        # 筛选弹窗（QFrame popup，勾选不关闭）
        self._filter_popup = _FilterPopup(self._filter_btn)
        self._filter_popup.toggled.connect(
            lambda name, checked, p: self._on_filter_toggled(name, checked, p))
        self._filter_btn.clicked.connect(self._toggle_filter_popup)
        self._build_filter_popup(json_path)

        # 按钮行放在 editor widget 的 buttonRow
        if self._editor_widget is not None:
            row = self._editor_widget.buttonRow
            # 清除旧按钮
            while row.count():
                item = row.takeAt(0)
                w = item.widget()
                if w:
                    w.setParent(None)
            row.addWidget(self._generate_btn, stretch=3)
            row.addWidget(self._ai_audio_btn, stretch=1)
            row.addWidget(self._filter_btn, stretch=1)
        else:
            # 回退：editor widget 未绑定时仍放在卡片区内
            btn_row_layout.addWidget(self._generate_btn, stretch=3)
            btn_row_layout.addWidget(self._ai_audio_btn, stretch=1)
            btn_row_layout.addWidget(self._filter_btn, stretch=1)
            self._layout.addWidget(btn_row)

        # 将角色数据缓存推送给 DubbingViewer，避免其重复读磁盘
        if self._contentspace:
            self._contentspace.set_script_character_data(
                self.get_char_colors(), self.get_char_enabled())
            # 角色数据变更后同步刷新配音卡片（颜色、启用状态、update_time 等）
            self._contentspace.refresh_script_view()

        return len(self._cards)

    def _toggle_filter_popup(self) -> None:
        """点击筛选按钮 → 切换弹窗显示/隐藏。"""
        if self._filter_popup is None:
            return
        if self._filter_popup.isVisible():
            self._filter_popup.hide()
        else:
            # 在按钮正下方弹出
            pos = self._filter_btn.mapToGlobal(
                self._filter_btn.rect().bottomLeft())
            self._filter_popup.move(pos)
            self._filter_popup.show()

    def _build_filter_popup(self, json_path: str) -> None:
        """根据 Characters.json 构建筛选弹窗 checkbox 列表。"""
        if self._filter_popup is None:
            return
        self._filter_popup.build(self._char_data, json_path)

    def _on_filter_toggled(self, name: str, enabled: bool, json_path: str) -> None:
        """更新 Characters.json 中角色的 enable 字段并刷新卡片。"""
        if not os.path.isfile(json_path):
            return
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for c in data.get("characters", []):
                if c.get("name") == name:
                    c["enable"] = enabled
                    break
            atomic_write_json(json_path, data)
        except Exception as e:
            self.log_error.emit(f"更新角色启用状态失败: {e}")
            return

        # 就地更新 _char_data 和卡片状态（不 rebuild，保持 popup 打开）
        for i, c in enumerate(self._char_data):
            if c.get("name") == name:
                c["enable"] = enabled
                if i < len(self._cards):
                    self._cards[i].set_enabled(enabled)
                break

        # 推送更新后的角色数据到 DubbingViewer + 刷新配音卡片
        if self._contentspace:
            self._contentspace.set_script_character_data(
                self.get_char_colors(), self.get_char_enabled())
            self._contentspace.refresh_script_view()
        self.filter_changed.emit()

    def rebuild(self, json_path: str) -> int:
        """重建卡片（用于音频变更后刷新）。"""
        return self.load_characters(json_path)

    # ------------------------------------------------------------------
    #  按钮事件处理
    # ------------------------------------------------------------------

    def _on_preview(self, card: CharacterCard) -> None:
        """试听 / 停止切换。"""
        audio_path = card.audio_path
        if not audio_path or not os.path.isfile(audio_path):
            return

        if self._audio_player.playbackState() == QMediaPlayer.PlayingState:
            prev = self._previewing_card
            self._previewing_card = None
            self._audio_player.stop()
            if prev is not None:
                prev.set_preview_playing(False)
        else:
            self._audio_player.setSource(QUrl.fromLocalFile(audio_path))
            self._audio_player.play()
            self._previewing_card = card
            card.set_preview_playing(True)

    def _on_preview_state_changed(self, state) -> None:
        """播放自然结束 → 自动恢复按钮为 ▶。"""
        if state == QMediaPlayer.StoppedState and self._previewing_card is not None:
            self._previewing_card.set_preview_playing(False)
            self._previewing_card = None

    def _on_pick_audio(self, card: CharacterCard) -> None:
        """选择 / 更改参考音频。"""
        path, _ = QFileDialog.getOpenFileName(
            None, "选择参考音频", "",
            "音频文件 (*.mp3 *.wav *.flac *.ogg);;所有文件 (*)"
        )
        if not path:
            return
        self._update_char_audio(card.json_path, card.char_id, path)
        self.rebuild(card.json_path)
        self.log_success.emit(f"已更新参考音频: {os.path.basename(path)}")

    def _on_ai_select(self, card: CharacterCard) -> None:
        """AI 根据音色推荐自动选择配音文件。"""
        if not self._ai:
            return

        cat_path = str(_TOOLSQT_ROOT / "Assets" / "audios" / "audios_characters.json")
        if not os.path.isfile(cat_path):
            self.log_error.emit(
                f"未找到 audios_characters.json\n"
                f"  查找路径: {cat_path}"
            )
            return
        safe_cat = cat_path.replace("\\", "/")

        prompt = (
            f"请读取 `{safe_cat}` 文件，"
            f"根据音色需求「{card.voice}」，从中选择最匹配的一个音频文件。"
            f"只返回一个 JSON 对象，格式："
            f'{{"path": "选中的相对路径", "voice": "文件名"}}'
        )

        self._ai_audio_char_id = card.char_id
        self._ai_audio_json_path = card.json_path
        self._ai_audio_voice = card.voice
        self.ai_selecting_changed.emit(True)

        if self._ai._is_busy:
            # 主 Session 忙碌 → 临时 Session
            target = self._project_dir
            self._ai.request_temp_session(
                prompt, target,
                on_done=lambda resp: self._process_single_response(resp),
                label="AI选配音")
        else:
            self._ai._append_user(prompt, "[🤖 AI选配音]")
            self._ai._set_busy(True)
            self._ai._send_message(prompt)

    # ------------------------------------------------------------------
    #  AI 响应处理
    # ------------------------------------------------------------------

    def is_ai_selecting(self) -> bool:
        return self._ai_audio_char_id >= 0 or bool(self._batch_audio_queue)

    def _process_batch_response(self, response: str) -> None:
        """解析批量 AI 选音响应并更新 Characters.json。

        供主 Session（handle_ai_response）和临时 Session 回调共用。
        完成后调用 self._batch_on_done（如果有）。
        """
        self.ai_selecting_changed.emit(False)
        queue = self._batch_audio_queue
        done_cb = self._batch_on_done
        self._batch_audio_queue = []
        self._batch_on_done = None

        json_path = os.path.join(self._project_dir, ".ai_project", "Characters.json") if self._project_dir else ""
        err = ""

        if not response.strip():
            err = "AI 批量配音选择未返回内容"
        else:
            match = re.search(r'\{[\s\S]*\}', response)
            if not match:
                err = "AI 批量配音选择返回格式错误"
            else:
                try:
                    result = json.loads(match.group())
                except json.JSONDecodeError:
                    err = "AI 批量配音选择 JSON 解析失败"
                else:
                    selections = result.get("selections", [])
                    if not selections:
                        err = "AI 批量配音选择返回空列表"
                    else:
                        ok = 0
                        for sel in selections:
                            name = sel.get("name", "")
                            rel_path = sel.get("path", "")
                            reason = sel.get("reason", "")
                            if not name or not rel_path:
                                continue
                            full_path = str(_TOOLSQT_ROOT / "Assets" / "audios" / rel_path.replace("\\", "/"))
                            if not os.path.isfile(full_path):
                                self.log_error.emit(f"AI 选择的音频不存在: {rel_path}")
                                continue
                            char = next((c for c in queue if c["name"] == name), None)
                            if char is None:
                                continue
                            if json_path:
                                self._update_char_audio(json_path, char["id"], full_path)
                            self.log_success.emit(
                                f"AI 已为「{name}」选择配音: {os.path.basename(full_path)}"
                                + (f"（{reason}）" if reason else "")
                            )
                            ok += 1
                        if json_path:
                            self.rebuild(json_path)
                        self.log_success.emit(f"批量选音完成: {ok}/{len(selections)} 个角色")

        if err:
            self.log_error.emit(err)

        if done_cb:
            done_cb()

    def _process_single_response(self, response: str) -> None:
        """解析单个 AI 选音响应并更新 Characters.json。

        供主 Session（handle_ai_response）和临时 Session 回调共用。
        """
        self.ai_selecting_changed.emit(False)
        char_id = self._ai_audio_char_id
        json_path = self._ai_audio_json_path
        self._ai_audio_char_id = -1
        self._ai_audio_json_path = ""
        self._ai_audio_voice = ""

        if not response.strip():
            self.log_error.emit("AI 配音选择未返回内容")
            return

        match = re.search(r'\{[^}]+\}', response)
        if not match:
            self.log_error.emit("AI 配音选择返回格式错误")
            return

        try:
            result = json.loads(match.group())
        except json.JSONDecodeError:
            self.log_error.emit("AI 配音选择返回的 JSON 解析失败")
            return

        audio_path = result.get("path", "")
        if not audio_path:
            return

        full_path = str(_TOOLSQT_ROOT / "Assets" / "audios" / audio_path.replace("\\", "/"))
        if not os.path.isfile(full_path):
            self.log_error.emit(f"AI 选择的音频文件不存在: {audio_path}")
            return

        self._update_char_audio(json_path, char_id, full_path)
        self.rebuild(json_path)
        self.log_success.emit(
            f"AI 已为角色选择配音: {os.path.basename(full_path)}")

    def handle_ai_response(self, response: str) -> bool:
        """处理主 Session 的 AI 响应。

        仅当响应内容确实匹配待处理的 AI 选音任务时才消费，
        防止误吞配音工作流的响应。
        """
        if self._batch_audio_queue:
            if self._is_batch_audio_response(response):
                self._process_batch_response(response)
                return True
            # 不是批量选音响应，放行给配音工作流

        if self._ai_audio_char_id < 0:
            return False

        if self._is_single_audio_response(response):
            self._process_single_response(response)
            return True
        return False

    @staticmethod
    def _is_batch_audio_response(response: str) -> bool:
        """检查响应是否包含批量选音 JSON（包含 selections 数组）。"""
        import re
        match = re.search(r'\{[\s\S]*\}', response)
        if not match:
            return False
        try:
            data = json.loads(match.group())
            return isinstance(data.get("selections"), list)
        except (json.JSONDecodeError, TypeError):
            return False

    @staticmethod
    def _is_single_audio_response(response: str) -> bool:
        """检查响应是否包含单个选音 JSON（包含 path 字段）。"""
        import re
        match = re.search(r'\{[^}]+\}', response)
        if not match:
            return False
        try:
            data = json.loads(match.group())
            return "path" in data
        except (json.JSONDecodeError, TypeError):
            return False

    # ------------------------------------------------------------------
    #  JSON 读写
    # ------------------------------------------------------------------

    def _update_char_audio(self, json_path: str, char_id: int, audio_path: str) -> None:
        """写入 reference_audio 到 Characters.json。"""
        if not os.path.isfile(json_path):
            return
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            name = ""
            for c in data.get("characters", []):
                if c.get("id") == char_id:
                    c["reference_audio"] = audio_path
                    name = c.get("name", "")
                    break
            atomic_write_json(json_path, data)
            # 级联更新：该角色所有配音分段的时间戳，使其在 TTS 时被重新生成
            if name:
                self._stamp_character_segments(name)
        except Exception as e:
            self.log_error.emit(f"更新角色参考音频失败: {e}")

    def _stamp_character_segments(self, character_name: str) -> None:
        """将项目中所有配音脚本里属于指定角色的段打上当前时间戳。

        角色参考音频变更后，其所有分段应被标记为"需重新生成"。
        """
        if not self._project_dir:
            return
        scripts_dir = os.path.join(self._project_dir, "DubbingScripts")
        if not os.path.isdir(scripts_dir):
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for fname in os.listdir(scripts_dir):
            if not fname.endswith("-Dubbing.json"):
                continue
            script_path = os.path.join(scripts_dir, fname)
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                changed = False
                for seg in data.get("script", []):
                    if seg.get("character") == character_name:
                        seg["update_time"] = now
                        changed = True
                if changed:
                    atomic_write_json(script_path, data)
            except Exception:
                pass

    # ------------------------------------------------------------------
    #  TTS 配音生成
    # ------------------------------------------------------------------

    def _check_and_start_tts(self, target: str) -> None:
        """自动选音完成后，检查是否还有启用角色缺少参考音频。"""
        enabled_chars = [c for c in self._char_data if c.get("enable", True)]
        missing_audio = [c.get("name", "?") for c in enabled_chars
                        if not c.get("reference_audio")]
        if missing_audio:
            self.log_error.emit(
                f"以下角色未配置参考音频，TTS 将跳过其分段：{', '.join(missing_audio)}\n"
                f"请先在角色卡片中手动选择参考音频，或填写音色推测后使用一键AI配音。")
        self._start_tts(target)

    def _start_tts(self, target: str) -> None:
        """启动 TTS 批量生成（内部方法，按钮状态已设置）。"""
        if not target:
            return
        # 确保角色数据已加载到内存缓存（重启后直接点 TTS 时 _char_data 可能为空）
        if not self._char_data:
            json_path = os.path.join(target, ".ai_project", "Characters.json")
            if os.path.isfile(json_path):
                self.load_characters(json_path)
        audio_map, emo_map, disabled = self.get_char_audio_maps()
        self._tts_client.generate_all(target, audio_map, emo_map, disabled)

    def _auto_select_missing_audio(self, target: str, json_path: str,
                                   on_done: Callable[[], None] | None = None) -> None:
        """检查 Characters.json 并批量 AI 选音。

        on_done 回调在选音完成后调用（含"无需选音"的情况）。
        一键AI配音不传 on_done；生成配音传入 on_done=lambda: self._start_tts(target)。
        """
        if not self._ai:
            if on_done:
                on_done()
            return

        cat_path = str(_TOOLSQT_ROOT / "Assets" / "audios" / "audios_characters.json")
        if not os.path.isfile(cat_path):
            self.log_error.emit(f"未找到 audios_characters.json: {cat_path}")
            if on_done:
                on_done()
            return
        safe_cat = cat_path.replace("\\", "/")

        # 收集缺失参考音频的启用角色
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            self.log_error.emit(f"读取角色配置失败: {e}")
            if on_done:
                on_done()
            return

        missing: list[dict] = []
        no_voice: list[str] = []
        for c in data.get("characters", []):
            if not c.get("enable", True):
                continue
            if c.get("reference_audio"):
                continue
            name = c.get("name", "")
            voice = c.get("voice_speculation", "")
            if not name:
                continue
            if voice:
                missing.append({"id": c.get("id"), "name": name, "voice": voice})
            else:
                no_voice.append(name)

        # 无法自动选音的角色：缺少 voice_speculation，AI 无从判断音色
        if no_voice:
            self.log_info.emit(
                f"⚠ 以下角色缺少音色推测，无法自动选音，请手动设置参考音频：{', '.join(no_voice)}")

        if not missing:
            if on_done:
                on_done()
            return

        self._batch_audio_queue = missing
        self._batch_on_done = on_done

        char_list = "；".join(
            f"{m['name']}（{m['voice']}）"
            for m in missing
        )
        prompt = (
            f"请读取 `{safe_cat}` 文件，为以下 {len(missing)} 个角色"
            f"从 audios_characters.json 中各选择一个最匹配的参考音频："
            f"{char_list}。"
            f"返回一个 JSON 对象，格式："
            f'{{"selections": ['
            f'{{"name": "角色名", "path": "相对路径", "voice": "音频文件名"}}'
            f']}}。'
            f"要求："
            f"1. 每个角色配置不同的音频文件，避免角色之间使用相同参考音色；"
            f"2. path 使用 audios_characters.json 中的相对路径（如 参考人声/中文/xxx.mp3）；"
            f"3. 如果找不到完全匹配的，选择最接近的音色。"
        )

        self.log_info.emit(
            f"检测到 {len(missing)} 个角色未配置参考音频，AI 正在自动选择…")

        if self._ai._is_busy:
            # 主 Session 忙碌 → 创建临时 Session
            self.ai_selecting_changed.emit(True)
            self._ai.request_temp_session(
                prompt, target,
                on_done=lambda resp: self._process_batch_response(resp),
                label="AI批量选配音")
        else:
            self._ai._append_user(prompt, "[🤖 AI批量选配音]")
            self._ai._set_busy(True)
            self._ai._send_message(prompt)
            self.ai_selecting_changed.emit(True)

    def generate_single_dubbing(self, script_path: str, project_dir: str) -> None:
        """为单个配音脚本生成 TTS 音频（含自动补齐参考音频）。"""
        if self._tts_running:
            self.log_info.emit("TTS 配音生成已在运行中")
            return
        if not project_dir:
            self.log_error.emit("无法确定项目目录，请先打开项目")
            return

        self._tts_running = True
        json_path = os.path.join(project_dir, ".ai_project", "Characters.json")
        if os.path.isfile(json_path):
            self._auto_select_missing_audio(project_dir, json_path,
                on_done=lambda: self._start_single_tts(script_path, project_dir))
        else:
            self._start_single_tts(script_path, project_dir)

    def _start_single_tts(self, script_path: str, target: str) -> None:
        """为单个脚本启动 TTS。"""
        if not self._char_data:
            json_path = os.path.join(target, ".ai_project", "Characters.json")
            if os.path.isfile(json_path):
                self.load_characters(json_path)
        audio_map, emo_map, disabled = self.get_char_audio_maps()
        self._tts_client.generate_one(script_path, target, audio_map, emo_map, disabled)

    def regenerate_segment(self, script_path: str, seg_id: int, project_dir: str) -> None:
        """为单个配音分段重新生成 TTS 音频（不含自动补齐参考音频）。"""
        if self._tts_running:
            self.log_info.emit("TTS 配音生成已在运行中，请等待完成后重试")
            return
        if not project_dir:
            self.log_error.emit("无法确定项目目录")
            return

        # 确保角色数据已加载
        if not self._char_data:
            json_path = os.path.join(project_dir, ".ai_project", "Characters.json")
            if os.path.isfile(json_path):
                self.load_characters(json_path)

        # 检查该段的角色是否有参考音频
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            seg = None
            for s in data.get("script", []):
                if s.get("id") == seg_id:
                    seg = s
                    break
            if seg is None:
                self.log_error.emit(f"未找到分段 #{seg_id}")
                return
            character = seg.get("character", "")
            if not character:
                self.log_error.emit("分段未绑定角色")
                return
        except Exception as e:
            self.log_error.emit(f"读取脚本失败: {e}")
            return

        audio_map, emo_map, disabled = self.get_char_audio_maps()
        ref = audio_map.get(character, "")
        if not ref:
            self.log_error.emit(
                f"角色「{character}」未配置参考音频，请先在角色卡片中设置")
            return

        self._tts_client.regenerate_segment(
            script_path, seg_id, project_dir, audio_map, emo_map, disabled)

    def generate_dubbing(self, project_dir: str = "") -> None:
        """启动 TTS 批量生成配音（含自动补齐参考音频）。"""
        if self._tts_running:
            self.log_info.emit("TTS 配音生成已在运行中")
            return
        target = project_dir or self._project_dir
        if not target:
            self.log_error.emit("无法确定项目目录，请先打开项目")
            return

        self._tts_running = True
        if self._generate_btn is not None:
            self._generate_btn.setText("⏹ 取消生成")
            self._generate_btn.setStyleSheet(
                "QPushButton {"
                "  font-size: 13px; font-weight: bold; padding: 6px 0;"
                "  background: #ef9a9a; color: #b71c1c; border: none; border-radius: 4px;"
                "}"
                "QPushButton:hover { background: #e57373; }"
                "QPushButton:pressed { background: #ef5350; }"
            )

        json_path = os.path.join(target, ".ai_project", "Characters.json")
        if os.path.isfile(json_path):
            self._auto_select_missing_audio(target, json_path,
                on_done=lambda: self._check_and_start_tts(target))
        else:
            self._start_tts(target)

    def _on_tts_progress(self, message: str) -> None:
        self.log_info.emit(message)

    def _on_audio_generated(self, script_path: str, seg_id, audio_path: str) -> None:
        """逐段写入音频路径到 DubbingScript.json，并实时更新卡片。"""
        from .TTSClient import TTSClient
        err = TTSClient.write_segment_audio(script_path, seg_id, audio_path)
        if err:
            self.log_error.emit(f"写入配音脚本失败: {err}")
        # 实时更新对应卡片上的音频按钮
        if self._contentspace:
            self._contentspace.update_script_audio(seg_id, audio_path)

    def _on_tts_finished(self, success: bool, message: str) -> None:
        self._tts_running = False
        self.tts_finished.emit()
        if self._generate_btn is not None:
            self._generate_btn.setText("🎙 批量生成配音")
            self._generate_btn.setStyleSheet(
                "QPushButton {"
                "  font-size: 13px; font-weight: bold; padding: 6px 0;"
                "  background: #4fc3f7; color: #fff; border: none; border-radius: 4px;"
                "}"
                "QPushButton:hover { background: #29b6f6; }"
                "QPushButton:pressed { background: #0288d1; }"
            )
        if success:
            self.log_success.emit(message)
        else:
            self.log_error.emit(message)

    def _on_ai_audio_batch(self) -> None:
        """一键AI配音：为大模型给所有未配置参考音频的角色自动选择配音。"""
        if not self._ai:
            self.log_error.emit("AI 助手未启用")
            return
        if self._tts_running:
            self.log_info.emit("TTS 生成中，请等待完成后再试")
            return
        target = self._project_dir
        if not target:
            self.log_error.emit("请先打开项目")
            return
        json_path = os.path.join(target, ".ai_project", "Characters.json")
        if not os.path.isfile(json_path):
            self.log_error.emit("未找到 Characters.json，请先生成")
            return

        # 检查是否有未配置的角色
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            self.log_error.emit("Characters.json 读取失败")
            return

        missing = [
            c for c in data.get("characters", [])
            if c.get("enable", True) and not c.get("reference_audio")
            and c.get("voice_speculation", "")
        ]
        if not missing:
            self.log_success.emit("全部角色已配置参考音频，无需 AI 选音")
            return

        # 清掉可能残留的回调，确保只选音不触发 TTS
        self._batch_on_done = None
        self._auto_select_missing_audio(target, json_path)

    def _on_generate_dubbing(self) -> None:
        """按钮点击：启动 / 取消 TTS。"""
        if self._generate_btn and self._generate_btn.text() == "⏹ 取消生成":
            self._tts_client.cancel()
            self._on_tts_finished(False, "用户取消配音生成")
        else:
            self.generate_dubbing()
