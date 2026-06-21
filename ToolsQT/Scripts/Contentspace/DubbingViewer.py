"""
DubbingViewer — 配音脚本卡片视图：QScrollArea + DubbingCardManager。
"""

import json
import os
from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from UI.Viewer.Ui_DubbingView import Ui_DubbingViewer
from Scripts.Skills.Dubbing import DubbingScriptCard, DubbingCardManager, get_emotion
from Scripts.Extention.JsonUtils import atomic_write_json


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class DubbingViewer(QWidget, Ui_DubbingViewer):
    """配音脚本卡片列表视图。"""

    segment_regenerate_requested = Signal(str, int)  # (script_path, seg_id)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._script_path: str = ""
        self._card_manager = DubbingCardManager(self.cardLayout)
        self._char_colors: dict[str, str] | None = None
        self._char_enabled: dict[str, bool] | None = None

    @property
    def card_manager(self) -> DubbingCardManager:
        return self._card_manager

    @property
    def script_path(self) -> str:
        return self._script_path

    def set_character_data(self, colors: dict[str, str], enabled: dict[str, bool]) -> None:
        """接收来自 CharacterCardManager 的角色数据缓存，避免重复磁盘读取。"""
        self._char_colors = colors
        self._char_enabled = enabled

    def load_script(self, script_path: str) -> int:
        self._script_path = script_path
        count = self._card_manager.load_script(
            script_path, self._char_colors, self._char_enabled)
        if count > 0:
            for card in self._card_manager.cards:
                card.on_char_changed = self._on_char_changed
                card.on_emotion_changed = self._on_emotion_changed
                card.on_emo_pick = self._on_emo_pick
                card.on_toggle_enable = self._on_toggle_enable
                card.on_text_edited = self._on_text_edited
                card.on_silent_time_changed = self._on_silent_time_changed
                card.on_update_time_clicked = self._on_update_time_clicked
        return count

    def update_segment_audio(self, seg_id, audio_path: str) -> None:
        """逐段更新卡片的音频状态标签（无需全量重建卡片列表）。"""
        for card in self._card_manager.cards:
            if card._seg.get("id") == seg_id:
                card.update_audio(audio_path)
                break

    def _on_char_changed(self, card: DubbingScriptCard, new_char: str) -> None:
        card._seg["character"] = new_char
        bg = self._card_manager.get_color(new_char)
        card.update_background(bg)
        if card.script_path:
            now = _now()
            self._update_segment(card.script_path, card._seg.get("id"),
                                 character=new_char, update_time=now)
            card.update_time_label(now)

    def _on_toggle_enable(self, card: DubbingScriptCard) -> None:
        """编号点击 → 保存启用/禁用状态到 JSON。"""
        if card.script_path:
            self._update_segment(card.script_path, card._seg.get("id"),
                                 enable=card._seg.get("enable", True))

    def _on_text_edited(self, card: DubbingScriptCard) -> None:
        """台词编辑 → 保存 text + update_time 到 JSON。"""
        if card.script_path:
            now = _now()
            self._update_segment(card.script_path, card._seg.get("id"),
                                 text=card._seg.get("text", ""), update_time=now)
            card.update_time_label(now)

    def _on_emotion_changed(self, card: DubbingScriptCard) -> None:
        """情绪向量变更 → 保存 custom_emotion 到 JSON。"""
        if card.script_path:
            vec = get_emotion(card._seg)
            now = _now()
            self._update_segment(card.script_path, card._seg.get("id"),
                                 custom_emotion=vec, update_time=now)
            card.update_time_label(now)

    def _on_silent_time_changed(self, card: DubbingScriptCard) -> None:
        """静音填充时长变更 → 保存到 JSON。"""
        if card.script_path:
            self._update_segment(card.script_path, card._seg.get("id"),
                                 silent_time=round(card._seg.get("silent_time", 0.0), 1))

    def _on_update_time_clicked(self, card: DubbingScriptCard) -> None:
        """点击 update_time 按钮 → 请求重新生成该段配音。"""
        seg_id = card._seg.get("id")
        if seg_id is not None:
            self.segment_regenerate_requested.emit(card.script_path, seg_id)

    def _on_emo_pick(self, card: DubbingScriptCard) -> None:
        current = card._seg.get("emotion_audio", "")
        if current:
            reply = QMessageBox.question(
                self, "情绪参考音频",
                f"已设置：{os.path.basename(current)}\n\n是否清除？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply != QMessageBox.Yes:
                return
            card.update_emotion_audio("")
            if card.script_path:
                now = _now()
                self._update_segment(card.script_path, card._seg.get("id"),
                                     emotion_audio="", update_time=now)
                card.update_time_label(now)
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "选择情绪参考音频", "",
            "音频文件 (*.mp3 *.wav *.flac *.ogg);;所有文件 (*)"
        )
        if not path:
            return
        card.update_emotion_audio(path)
        if card.script_path:
            now = _now()
            self._update_segment(card.script_path, card._seg.get("id"),
                                 emotion_audio=path, update_time=now)
            card.update_time_label(now)

    @staticmethod
    def _update_segment(script_path: str, seg_id, **fields) -> None:
        """原子更新 DubbingScript.json 中指定段的字段。"""
        if not os.path.isfile(script_path):
            return
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for seg in data.get("script", []):
                if seg.get("id") == seg_id:
                    seg.update(fields)
                    break
            atomic_write_json(script_path, data)
        except Exception:
            pass
