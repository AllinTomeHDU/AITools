"""
DubbingCard — 配音脚本分段卡片。

DubbingScriptCard: 单个分段卡片（QFrame + Ui_DubbingCard）
DubbingCardManager: 管理卡片列表、角色颜色、emotion_audio 等
"""

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal

logger = logging.getLogger(__name__)
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QTextEdit,
)

from UI.Popup.Ui_EmotionEditor import Ui_EmotionEditor

from UI.Dynamic.Ui_DubbingCard import Ui_DubbingCard


# ---- 情绪向量 → 可读标签 ------------------------------------------------
_EMO_NAMES = ["高兴", "愤怒", "悲伤", "恐惧", "反感", "低落", "惊讶", "平静"]

# 情绪预设文件路径
_REF_EMOTIONS_JSON = str(Path(__file__).parent / "Refrence" / "refrence_emotions.json")

# 默认预设（文件不存在时的兜底）
_DEFAULT_PRESETS = [
    ("平静叙述", [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]),
    ("略微开心", [0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7]),
    ("明显开心", [0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5]),
    ("略微愤怒", [0.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7]),
    ("明显愤怒", [0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5]),
    ("悲伤低沉", [0.0, 0.0, 0.4, 0.0, 0.0, 0.1, 0.0, 0.5]),
    ("恐惧颤抖", [0.0, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.5]),
    ("惊讶",      [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.5]),
    ("惊喜",      [0.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.5]),
    ("反感",      [0.0, 0.0, 0.0, 0.0, 0.5, 0.0, 0.0, 0.5]),
    ("低落",      [0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.0, 0.5]),
    ("紧张",      [0.0, 0.0, 0.0, 0.4, 0.0, 0.1, 0.0, 0.5]),
    ("疑惑",      [0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.4, 0.5]),
    ("坚定",      [0.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7]),
    ("温柔",      [0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.7]),
]


def _load_emotion_presets() -> list[tuple[str, list[float]]]:
    """从 refrence_emotions.json 加载情绪预设，失败则用默认值。"""
    if os.path.isfile(_REF_EMOTIONS_JSON):
        try:
            with open(_REF_EMOTIONS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            presets = []
            items = data if isinstance(data, list) else data.get("presets", [])
            for p in items:
                name = p.get("name", "")
                vec = p.get("vector", [])
                if name and isinstance(vec, list) and len(vec) == 8:
                    presets.append((name, [float(v) for v in vec]))
            if presets:
                return presets
        except Exception as e:
            logger.error(f"加载情绪预设文件失败: {e}")
    return list(_DEFAULT_PRESETS)


# 当前生效的情绪预设（模块加载时读取一次）
_EMO_PRESETS = _load_emotion_presets()


def _match_emotion_preset(emotion) -> int:
    """返回与给定 emotion 向量最接近的预设下标。"""
    if not isinstance(emotion, list) or len(emotion) != 8:
        return 0  # 默认平静叙述
    best, best_dist = 0, float("inf")
    for i, (_, vec) in enumerate(_EMO_PRESETS):
        dist = sum((a - b) ** 2 for a, b in zip(emotion, vec))
        if dist < best_dist:
            best_dist = dist
            best = i
    return best


def get_emotion(seg: dict) -> list:
    """获取段的情绪向量：custom_emotion 优先，回退 emotion，最终默认平静。"""
    for key in ("custom_emotion", "emotion"):
        v = seg.get(key)
        if isinstance(v, list) and len(v) == 8:
            return [float(x) for x in v]
    return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def _clear_json_audio(script_path: str, seg_id) -> None:
    """直接清空 DubbingScript.json 中指定段的 seg_audio 字段。"""
    if not script_path or not os.path.isfile(script_path):
        return
    try:
        import json
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for seg in data.get("script", []):
            if seg.get("id") == seg_id:
                seg["seg_audio"] = ""
                from Scripts.Extention.JsonUtils import atomic_write_json
                atomic_write_json(script_path, data)
                return
    except Exception:
        pass


def emo_label(emotion) -> str:
    """将 emotion 转为可读标签。支持 8 维向量和兼容旧文本格式。"""
    if isinstance(emotion, list) and len(emotion) == 8:
        dominant_idx = max(range(7), key=lambda i: emotion[i])
        if emotion[dominant_idx] > 0.1 and emotion[7] < 0.9:
            return f"[{_EMO_NAMES[dominant_idx]}]"
        return ""
    if isinstance(emotion, str) and emotion.strip():
        return f"[{emotion}]"
    return ""


# =========================================================================
#  EmotionEditorDialog — 8 维情绪向量编辑器
# =========================================================================

class EmotionEditorDialog(QDialog, Ui_EmotionEditor):
    """情绪向量编辑弹窗：8 个滑块 + 预设快速选择。"""

    def __init__(self, current: list, original: list | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._result: list | None = None
        self._sliders: list[QSlider] = []
        self._val_labels: list[QLabel] = []
        self._original = list(original) if original else list(current)

        # 预设按钮
        for name, vec in _EMO_PRESETS:
            btn = QPushButton(name)
            btn.setFixedHeight(24)
            btn.setStyleSheet(
                "QPushButton {"
                "  font-size: 11px; padding: 2px 8px;"
                "  background: #fff3e0; border: 1px solid #ffcc80;"
                "  border-radius: 3px; color: #e65100;"
                "}"
                "QPushButton:hover { background: #ffe0b2; }"
            )
            btn.clicked.connect(lambda _c, v=vec: self._apply_preset(v))
            self.presetLayout.addWidget(btn)

        # 底部按钮样式（统一橙黄色）
        action_btn = (
            "QPushButton {"
            "  font-size: 12px; padding: 6px 18px;"
            "  background: #e67e22; color: #fff;"
            "  border: none; border-radius: 4px;"
            "}"
            "QPushButton:hover { background: #f57c00; }"
            "QPushButton:pressed { background: #e65100; }"
        )
        for btn in (self.okBtn, self.resetBtn, self.cancelBtn):
            btn.setStyleSheet(action_btn)

        # 8 维滑块
        for i, name in enumerate(_EMO_NAMES):
            lbl = QLabel(name)
            lbl.setStyleSheet("font-size: 12px; color: #555;")
            lbl.setFixedWidth(36)
            self.sliderGrid.addWidget(lbl, i, 0)

            slider = QSlider(Qt.Horizontal)
            # 其他情绪 0.0~0.5，平静 0.5~1.0
            if i == 7:
                slider.setRange(50, 100)
            else:
                slider.setRange(0, 50)
            val = current[i] if i < len(current) else 0.0
            lo, hi = slider.minimum() / 100, slider.maximum() / 100
            val = max(lo, min(val, hi))
            slider.setValue(int(val * 100))
            slider.valueChanged.connect(
                lambda _v, s=slider, idx=i: self._on_slider_changed(s, idx)
            )
            self.sliderGrid.addWidget(slider, i, 1)
            self._sliders.append(slider)

            val_lbl = QLabel(f"{val:.2f}")
            val_lbl.setStyleSheet("font-size: 12px; color: #e67e22; font-weight: bold;")
            val_lbl.setFixedWidth(34)
            val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.sliderGrid.addWidget(val_lbl, i, 2)
            self._val_labels.append(val_lbl)

        # 初始显示总和
        self._update_sum_label()

        # 信号
        self.okBtn.clicked.connect(self._on_accept)
        self.cancelBtn.clicked.connect(self.reject)
        self.resetBtn.clicked.connect(self._on_reset)

    def _on_slider_changed(self, slider: QSlider, idx: int) -> None:
        self._val_labels[idx].setText(f"{slider.value() / 100:.2f}")
        self._update_sum_label()

    def _apply_preset(self, vec: list) -> None:
        for i, v in enumerate(vec):
            if i < len(self._sliders):
                self._sliders[i].setValue(int(v * 100))
        self._update_sum_label()

    def _update_sum_label(self) -> None:
        total = sum(s.value() / 100 for s in self._sliders)
        self.sumLabel.setText(f"Σ = {total:.2f}")
        if 0.9 <= total <= 1.1:
            color = "#4caf50"  # 绿色：合理
        elif 0.6 <= total <= 1.4:
            color = "#ff9800"  # 橙色：偏极端
        else:
            color = "#f44336"  # 红色：需调整
        self.sumLabel.setStyleSheet(
            f"font-size: 14px; font-weight: bold; color: {color}; padding: 2px 0;"
        )

    def _on_reset(self) -> None:
        """重置所有滑块到打开时的原始值。"""
        for i, v in enumerate(self._original):
            if i < len(self._sliders):
                self._sliders[i].setValue(int(v * 100))

    def _on_accept(self) -> None:
        raw = [s.value() / 100 for s in self._sliders]
        total = sum(raw)
        if total > 0:
            self._result = [v / total for v in raw]
        else:
            self._result = raw
        self.accept()

    @property
    def result(self) -> list | None:
        return self._result


# =========================================================================
#  DubbingScriptCard — 单个配音分段卡片
# =========================================================================

class DubbingScriptCard(QFrame, Ui_DubbingCard):
    """单个配音脚本分段卡片。"""

    update_time_enabled: bool = False  # 类变量：TTS 模型就绪时设为 True

    # 回调（由外部管理）
    on_char_changed: callable = lambda *args: None
    on_emotion_changed: callable = lambda *args: None
    on_emo_pick: callable = lambda *args: None
    on_toggle_enable: callable = lambda *args: None
    on_text_edited: callable = lambda *args: None
    on_silent_time_changed: callable = lambda *args: None
    on_update_time_clicked: callable = lambda card: None

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._seg: dict = {}
        self._script_path: str = ""

        # 连接按钮信号
        self.emoBtn.clicked.connect(lambda: self.on_emo_pick(self))
        self.audioLabel.linkActivated.connect(self._on_audio_click)
        self.emoLabel.linkActivated.connect(lambda: self._on_emo_label_click())
        self.idLabel.mousePressEvent = lambda e: self._on_id_toggle()
        self.textLabel.mouseDoubleClickEvent = lambda e: self._on_edit_text()
        self.charCombo.currentTextChanged.connect(self._on_char_combo_changed)

        # 静音填充时长输入框（插入到 emoBtn 左侧）
        self.silentSpin = QDoubleSpinBox()
        self.silentSpin.setRange(0.0, 10.0)
        self.silentSpin.setSingleStep(0.1)
        self.silentSpin.setDecimals(1)
        self.silentSpin.setPrefix("静音填充 ")
        self.silentSpin.setSuffix(" s")
        self.silentSpin.setFixedWidth(95)
        self.silentSpin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.silentSpin.setStyleSheet(
            "QDoubleSpinBox { font-size: 11px; color: #555; "
            "border: 1px solid #ccc; border-radius: 3px; padding: 1px 4px; }"
        )
        self.silentSpin.valueChanged.connect(self._on_silent_changed)
        # 插入到 header 布局中 emoBtn 之前
        hdr: QHBoxLayout = self.header
        idx = hdr.indexOf(self.emoBtn)
        hdr.insertWidget(idx, self.silentSpin)

        # update_time 按钮（插入 emoLabel 右侧、spacer 之前）
        self.timeBtn = QPushButton()
        self.timeBtn.setFixedHeight(20)
        self.timeBtn.setCursor(Qt.PointingHandCursor)
        self.timeBtn.setToolTip("点击重新生成此段配音")
        self.timeBtn.setStyleSheet(
            "QPushButton {"
            "  font-size: 10px; padding: 0 6px;"
            "  color: #0277bd; background: #e1f5fe;"
            "  border: 1px solid #81d4fa; border-radius: 3px;"
            "}"
            "QPushButton:hover { background: #b3e5fc; border-color: #4fc3f7; }"
            "QPushButton:pressed { background: #81d4fa; }"
            "QPushButton:disabled { color: #999; background: #f5f5f5; "
            "  border: 1px solid #e0e0e0; }"
            "QToolTip { color: #555; background: #f0f0f0;"
            "  border: 1px solid #ccc; }"
        )
        self.timeBtn.clicked.connect(lambda: self.on_update_time_clicked(self))
        self.timeBtn.setEnabled(False)  # 默认禁用，TTS 模型就绪后才启用
        self.timeBtn.hide()
        spacer_idx = hdr.indexOf(self.headerSpacer)
        hdr.insertWidget(spacer_idx, self.timeBtn)

        # 内联文本编辑器（双击时替换 textLabel）
        self._text_editor = QTextEdit(self)
        self._text_editor.setStyleSheet(
            "font-size: 15px; color: #222; padding: 2px; border: 1px solid #e67e22;"
        )
        self._text_editor.hide()
        self._text_editor.setAcceptRichText(False)
        self._text_editor.installEventFilter(self)

        # emoLabel / audioLabel hover 效果
        self.emoLabel.installEventFilter(self)
        self.audioLabel.installEventFilter(self)
        self._emo_text_base: str = ""
        self._audio_text_base: str = ""

    @property
    def seg(self) -> dict:
        return self._seg

    @property
    def script_path(self) -> str:
        return self._script_path

    @property
    def character(self) -> str:
        return self.charCombo.currentText()

    def populate(self, seg: dict, bg: str, all_characters: list[str],
                 script_path: str) -> None:
        """根据分段数据填充卡片。"""
        self._seg = seg
        self._script_path = script_path

        seg_id = seg.get("id", "?")
        character = seg.get("character", "?")
        emotion = seg.get("emotion", "")
        emotion_audio = seg.get("emotion_audio", "")
        text = seg.get("text", "")
        audio = seg.get("seg_audio", "")

        # text 可能是数组（合并后的多句）或字符串（单句）
        if isinstance(text, list):
            display_text = "\n".join(text)
        else:
            display_text = str(text)

        # 背景色
        self.setStyleSheet(
            f"QFrame {{ background: {bg}; border: 1px solid #e0e0e0; "
            "border-radius: 4px; }"
        )

        # 编号按钮（点击切换启用/禁用）
        self.idLabel.setText(f"<b>#{seg_id}</b>")
        self.idLabel.setStyleSheet("font-size: 11px; color: #888;")
        self.idLabel.setCursor(Qt.PointingHandCursor)
        self.idLabel.setToolTip("点击禁用 / 启用此配音段落")

        # 角色下拉框
        self.charCombo.blockSignals(True)
        self.charCombo.clear()
        if all_characters:
            self.charCombo.addItems(all_characters)
        else:
            self.charCombo.addItem(character)
        if character in (all_characters or []):
            self.charCombo.setCurrentText(character)
        self.charCombo.blockSignals(False)

        # 初始化 custom_emotion
        custom = seg.get("custom_emotion")
        if not custom or not isinstance(custom, list) or len(custom) != 8:
            if isinstance(emotion, list) and len(emotion) == 8:
                self._seg["custom_emotion"] = list(emotion)
            else:
                self._seg["custom_emotion"] = [0,0,0,0,0,0,0,1.0]

        # 情绪标签按钮（始终显示）
        self._refresh_emo_label()

        self.charCombo.setStyleSheet(
            "font-size: 12px; font-weight: bold; color: #333; "
            "border: 1px solid #888; border-radius: 3px; padding: 2px 4px;"
        )

        # 情绪参考按钮
        has_emo_audio = bool(emotion_audio)
        self.emoBtn.setToolTip(
            "设置情绪参考音频" if not has_emo_audio
            else f"情绪参考: {os.path.basename(emotion_audio)}"
        )
        self.emoBtn.setStyleSheet(
            "QPushButton { font-size: 11px; padding: 1px 6px; "
            "background: #fce4ec; border: 1px solid #f48fb1; border-radius: 3px; }"
            "QPushButton:hover { background: #f8bbd0; border-color: #f06292; }"
            "QPushButton:pressed { background: #f48fb1; }"
            "QToolTip { color: #555; background: #f0f0f0; border: 1px solid #ccc; }"
            if has_emo_audio else
            "QPushButton { font-size: 11px; padding: 1px 6px; "
            "background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 3px; }"
            "QPushButton:hover { background: #eeeeee; border-color: #bdbdbd; }"
            "QPushButton:pressed { background: #e0e0e0; }"
            "QToolTip { color: #555; background: #f0f0f0; border: 1px solid #ccc; }"
        )

        # 静音填充时长
        st = seg.get("silent_time", 0.0)
        try:
            st = float(st)
        except (ValueError, TypeError):
            st = 0.0
        self.silentSpin.blockSignals(True)
        self.silentSpin.setValue(st)
        self.silentSpin.blockSignals(False)

        # 音频状态
        if audio and os.path.isfile(audio):
            # 文件存在 → 可点击试听
            audio_name = os.path.basename(audio)
            self._audio_text_base = f'<a href="play" style="color:#27ae60;text-decoration:none;">🎵 {audio_name}</a>'
            self.audioLabel.setText(self._audio_text_base)
            self.audioLabel.setCursor(Qt.PointingHandCursor)
            self.audioLabel.setToolTip("点击试听配音")
        elif audio:
            # 有路径但文件缺失 → 清空 seg_audio
            self._seg["seg_audio"] = ""
            self._audio_text_base = ""
            _clear_json_audio(script_path, seg.get("id"))
            self.audioLabel.setText("⏳ 未生成")
            self.audioLabel.setStyleSheet("font-size: 10px; color: #999; padding: 0 4px;")
            self.audioLabel.setCursor(Qt.ArrowCursor)
            self.audioLabel.setToolTip("")
        else:
            # 未生成
            self._audio_text_base = ""
            self.audioLabel.setText("⏳ 未生成")
            self.audioLabel.setStyleSheet("font-size: 10px; color: #999; padding: 0 4px;")
            self.audioLabel.setCursor(Qt.ArrowCursor)
            self.audioLabel.setToolTip("")
        # 统一通过 _refresh_time_btn 控制 🕐 按钮和底部时间标签
        self._refresh_time_btn()

        # 台词文本
        self.textLabel.setText(display_text)

    def update_background(self, bg: str) -> None:
        """更新背景色（角色切换时调用）。"""
        self.setStyleSheet(
            f"QFrame {{ background: {bg}; border: 1px solid #e0e0e0; "
            "border-radius: 4px; }"
        )

    def _on_audio_click(self, _link: str) -> None:
        """点击试听已生成的配音。"""
        audio = self._seg.get("seg_audio", "")
        if audio and os.path.isfile(audio):
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
            if not hasattr(self, '_audio_player'):
                self._audio_player = QMediaPlayer(self)
                self._audio_out = QAudioOutput(self)
                self._audio_player.setAudioOutput(self._audio_out)
            self._audio_player.setSource(QUrl.fromLocalFile(audio))
            self._audio_player.play()

    def _on_silent_changed(self, val: float) -> None:
        """静音填充时长变更 → 写入 seg 并通知外部保存。"""
        self._seg["silent_time"] = round(val, 1)
        self.on_silent_time_changed(self)

    def _on_id_toggle(self) -> None:
        """点击编号 → 切换此段的启用/禁用。"""
        enabled = self._seg.get("enable", True)
        self._seg["enable"] = not enabled
        self.set_enabled(not enabled)
        self.on_toggle_enable(self)

    def _on_edit_text(self) -> None:
        """双击台词 → 内联编辑。"""
        text = self._seg.get("text", "")
        if isinstance(text, list):
            current = "\n".join(text)
        else:
            current = str(text)
        self._text_editor.setPlainText(current)
        self._text_editor.setGeometry(self.textLabel.geometry())
        self._text_editor.raise_()
        self._text_editor.show()
        self._text_editor.setFocus()

    def _finish_edit_text(self) -> None:
        """完成内联编辑，保存并恢复显示。"""
        if not self._text_editor.isVisible():
            return
        result = self._text_editor.toPlainText()
        self._text_editor.hide()

        text = self._seg.get("text", "")
        if isinstance(text, list):
            current = "\n".join(text)
            is_array = True
        else:
            current = str(text)
            is_array = False
        if result == current:
            return
        if is_array:
            self._seg["text"] = [line for line in result.split("\n")]
        else:
            self._seg["text"] = result
        display = "\n".join(self._seg["text"]) if isinstance(self._seg["text"], list) else self._seg["text"]
        self.textLabel.setText(display)
        self.on_text_edited(self)

    def eventFilter(self, obj, event) -> bool:
        if obj is self.emoLabel and self._emo_text_base:
            from PySide6.QtCore import QEvent
            if event.type() == QEvent.Enter:
                self.emoLabel.setText(
                    self._emo_text_base.replace("text-decoration:none", "text-decoration:underline")
                )
            elif event.type() == QEvent.Leave:
                self.emoLabel.setText(self._emo_text_base)
        if obj is self.audioLabel and self._audio_text_base:
            from PySide6.QtCore import QEvent
            if event.type() == QEvent.Enter:
                self.audioLabel.setStyleSheet("font-size: 11px; color: #27ae60; padding: 0 4px;")
            elif event.type() == QEvent.Leave:
                self.audioLabel.setStyleSheet("font-size: 10px; color: #27ae60; padding: 0 4px;")
        if obj is self._text_editor:
            from PySide6.QtCore import QEvent
            from PySide6.QtCore import Qt as QtCore
            if event.type() == QEvent.FocusOut:
                self._finish_edit_text()
            elif event.type() == QEvent.KeyPress:
                key = getattr(event, 'key', lambda: None)()
                if key == QtCore.Key_Return and not (event.modifiers() & QtCore.ShiftModifier):
                    self._finish_edit_text()
                    return True
        return super().eventFilter(obj, event)

    def _on_char_combo_changed(self, text: str) -> None:
        """用户通过下拉框切换角色 → 触发回调保存变更。"""
        if text and self._seg:
            self.on_char_changed(self, text)

    def _on_emo_label_click(self) -> None:
        """点击情绪标签 → 打开编辑器（编辑 custom_emotion，重置目标为 emotion）。"""
        current = get_emotion(self._seg)
        if not isinstance(current, list) or len(current) != 8:
            current = [0,0,0,0,0,0,0,1.0]
        original = self._seg.get("emotion")
        if not isinstance(original, list) or len(original) != 8:
            original = list(current)
        dlg = EmotionEditorDialog(current, original, self)
        if dlg.exec() == QDialog.Accepted and dlg.result is not None:
            self._seg["custom_emotion"] = dlg.result
            self._refresh_emo_label()
            self.on_emotion_changed(self)

    def _refresh_emo_label(self) -> None:
        """刷新情绪标签——始终显示，点击可编辑，tooltip 显示向量值。"""
        vec = get_emotion(self._seg)
        tag = emo_label(vec)
        is_calm = not bool(tag)
        if is_calm:
            self._emo_text_base = '<a href="edit" style="color:#999;text-decoration:none;">[平静]</a>'
            self.emoLabel.setStyleSheet(
                "font-size: 11px; background: #f5f5f5; "
                "padding: 1px 8px; border-radius: 3px;"
            )
        else:
            self._emo_text_base = f'<a href="edit" style="color:#e67e22;text-decoration:none;">{tag}</a>'
            self.emoLabel.setStyleSheet(
                "font-size: 11px; background: #fdf2e9; "
                "padding: 1px 8px; border-radius: 3px;"
            )
        self.emoLabel.setText(self._emo_text_base)
        self.emoLabel.setVisible(True)
        self.emoLabel.setCursor(Qt.PointingHandCursor)
        self.emoLabel.setToolTip(
            f"高兴:{vec[0]:.2f} 愤怒:{vec[1]:.2f} 悲伤:{vec[2]:.2f} 恐惧:{vec[3]:.2f} "
            f"反感:{vec[4]:.2f} 低落:{vec[5]:.2f} 惊讶:{vec[6]:.2f} 平静:{vec[7]:.2f}"
        )

    def update_time_label(self, stamp: str) -> None:
        """刷新卡片上的时间戳显示。"""
        self._seg["update_time"] = stamp
        self._refresh_time_btn()

    def _refresh_time_btn(self) -> None:
        """根据 seg_audio 与 update_time 的对比，决定 timeBtn 的显示/隐藏。

        timeBtn 始终在 header 中 emoLabel 右侧，永不单独成行。
        仅在类变量 update_time_enabled=True 时可点击。"""
        audio = self._seg.get("seg_audio", "")
        update_time = self._seg.get("update_time", "")
        self.timeLabel.hide()
        enabled = DubbingScriptCard.update_time_enabled
        if update_time and (not audio or not os.path.isfile(audio)):
            self.timeBtn.setText(f"🕐 {update_time}")
            self.timeBtn.setEnabled(enabled)
            self.timeBtn.setToolTip(
                "点击重新生成此段配音" if enabled
                else "长按「文字配音」加载 TTS 模型后可点击")
            self.timeBtn.show()
        elif audio and os.path.isfile(audio) and update_time:
            try:
                from datetime import datetime
                card_ts = datetime.strptime(update_time, "%Y-%m-%d %H:%M:%S").timestamp()
                if card_ts > os.path.getmtime(audio):
                    self.timeBtn.setText(f"🕐 {update_time}")
                    self.timeBtn.setEnabled(enabled)
                    self.timeBtn.setToolTip(
                        "点击重新生成此段配音" if enabled
                        else "长按「文字配音」加载 TTS 模型后可点击")
                    self.timeBtn.show()
                    return
            except (ValueError, OSError):
                pass
            self.timeBtn.hide()
        else:
            self.timeBtn.hide()

    def update_emotion_audio(self, path: str) -> None:
        """更新情绪参考音频显示。"""
        self._seg["emotion_audio"] = path
        has_emo = bool(path)
        self.emoBtn.setToolTip(
            "设置情绪参考音频" if not has_emo
            else f"情绪参考: {os.path.basename(path)}"
        )
        self.emoBtn.setStyleSheet(
            "QPushButton { font-size: 11px; padding: 1px 6px; "
            "background: #fce4ec; border: 1px solid #f48fb1; border-radius: 3px; }"
            "QPushButton:hover { background: #f8bbd0; border-color: #f06292; }"
            "QPushButton:pressed { background: #f48fb1; }"
            "QToolTip { color: #555; background: #f0f0f0; border: 1px solid #ccc; }"
            if has_emo else
            "QPushButton { font-size: 11px; padding: 1px 6px; "
            "background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 3px; }"
            "QPushButton:hover { background: #eeeeee; border-color: #bdbdbd; }"
            "QPushButton:pressed { background: #e0e0e0; }"
            "QToolTip { color: #555; background: #f0f0f0; border: 1px solid #ccc; }"
        )

    def set_enabled(self, enabled: bool) -> None:
        """启用/禁用卡片交互（保留编号按钮可点击以恢复）。"""
        seg_id = self._seg.get("id", "?")
        if enabled:
            self.idLabel.setText(f"<b>#{seg_id}</b>")
            self.idLabel.setStyleSheet("font-size: 11px; color: #888;")
            self.idLabel.setCursor(Qt.PointingHandCursor)
            self.textLabel.setStyleSheet("font-size: 15px; color: #222; padding: 2px 0;")
            self.timeLabel.setStyleSheet("font-size: 10px; color: #bbb; padding: 0;")
            self.audioLabel.setStyleSheet("font-size: 10px; color: #27ae60; padding: 0 4px;")
            self.charCombo.setEnabled(True)
            self.emoBtn.setEnabled(True)
            self.silentSpin.setEnabled(True)
            self.timeBtn.setEnabled(DubbingScriptCard.update_time_enabled)
        else:
            self.setStyleSheet(
                "QFrame { background: #e8e8e8; border: 1px solid #ddd; "
                "border-radius: 4px; }"
            )
            self.idLabel.setText(f"<s>#{seg_id}</s>")
            self.idLabel.setStyleSheet("font-size: 11px; color: #ccc;")
            self.idLabel.setCursor(Qt.PointingHandCursor)
            self.textLabel.setStyleSheet("font-size: 15px; color: #bbb; padding: 2px 0;")
            self.timeLabel.setStyleSheet("font-size: 10px; color: #ddd; padding: 0;")
            self.audioLabel.setStyleSheet("font-size: 10px; color: #bbb; padding: 0 4px;")
            self.charCombo.setEnabled(False)
            self.emoBtn.setEnabled(False)
            self.silentSpin.setEnabled(False)
            self.timeBtn.setEnabled(False)

    def update_audio(self, audio_path: str) -> None:
        """更新音频状态标签（含试听链接、timeBtn 刷新）。"""
        self._seg["seg_audio"] = audio_path
        if audio_path and os.path.isfile(audio_path):
            audio_name = os.path.basename(audio_path)
            self._audio_text_base = f'<a href="play" style="color:#27ae60;text-decoration:none;">🎵 {audio_name}</a>'
            self.audioLabel.setText(self._audio_text_base)
            self.audioLabel.setCursor(Qt.PointingHandCursor)
            self.audioLabel.setToolTip("点击试听配音")
        else:
            self._audio_text_base = ""
            self.audioLabel.setText("⏳ 未生成")
            self.audioLabel.setStyleSheet("font-size: 10px; color: #999; padding: 0 4px;")
            self.audioLabel.setCursor(Qt.ArrowCursor)
            self.audioLabel.setToolTip("")
        self._refresh_time_btn()


# =========================================================================
#  DubbingCardManager — 卡片列表管理
# =========================================================================

class DubbingCardManager:
    """管理配音脚本卡片列表、角色颜色分配。"""

    def __init__(self, layout) -> None:
        self._layout = layout  # QVBoxLayout
        self._cards: list[DubbingScriptCard] = []
        self.char_colors: dict[str, str] = {"旁白": "transparent"}
        self._all_characters: list[str] = []

    def clear(self) -> None:
        """移除所有卡片。"""
        for c in self._cards:
            c.deleteLater()
        self._cards.clear()
        self.char_colors = {"旁白": "transparent"}
        self._all_characters = []

        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w:
                self._layout.removeWidget(w)

    def load_script(self, script_path: str,
                    char_colors: dict[str, str] | None = None,
                    char_enabled: dict[str, bool] | None = None) -> int:
        """解析 DubbingScript.json 并构建卡片。返回卡片数量。

        char_colors / char_enabled 可由调用方从 CharacterCardManager 缓存传入，
        避免重复磁盘读取。未传入时回退到从 Characters.json 读取。
        """
        self.clear()

        try:
            with open(script_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            logger.error(f"读取配音脚本失败: {e}")
            return 0

        segments = data.get("script", [])
        if not segments:
            return 0

        # 收集所有角色名
        self._all_characters = sorted(set(
            seg.get("character", "") for seg in segments if seg.get("character", "")
        ))

        # 角色颜色 + 启用状态：优先使用调用方传入的缓存，否则读磁盘
        if char_colors is not None:
            self.char_colors = dict(char_colors)
            self.char_colors.setdefault("旁白", "transparent")
        else:
            self.char_colors = {"旁白": "transparent"}
        if char_enabled is None:
            char_enabled = {}

        # 未传入时回退磁盘读取
        if char_colors is None or not char_enabled:
            project_dir = os.path.dirname(os.path.dirname(script_path))
            chars_path = os.path.join(project_dir, ".ai_project", "Characters.json")
            if os.path.isfile(chars_path):
                try:
                    with open(chars_path, "r", encoding="utf-8") as f:
                        chars = json.load(f)
                    for c in chars.get("characters", []):
                        name = c.get("name", "")
                        if not name:
                            continue
                        if char_colors is None:
                            color = c.get("color", "")
                            if color:
                                self.char_colors[name] = color
                        if not char_enabled:
                            char_enabled[name] = c.get("enable", True)
                except Exception as e:
                    logger.error(f"读取角色颜色配置失败: {e}")

        # 构建卡片
        for seg in segments:
            char = seg.get("character", "")
            bg = self.char_colors.get(char, "transparent")
            card = DubbingScriptCard()
            card.populate(seg, bg, self._all_characters, script_path)
            # 卡片启用条件：角色启用 + 分段启用
            card_enabled = char_enabled.get(char, True) and seg.get("enable", True)
            card.set_enabled(card_enabled)
            self._cards.append(card)
            self._layout.addWidget(card)

        self._layout.addStretch()
        return len(self._cards)

    def get_color(self, character: str) -> str:
        """获取角色颜色，优先从 Characters.json 读取。"""
        return self.char_colors.get(character, "transparent")

    @property
    def cards(self) -> list[DubbingScriptCard]:
        return self._cards

    @property
    def all_characters(self) -> list[str]:
        return self._all_characters
