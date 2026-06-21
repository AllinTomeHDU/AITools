"""
SettingsViewer - 功能设置面板。
布局: UI/Settings/SettingsView.ui（侧边栏 + 卡片区）
卡片: UI/Dynamic/EmotionPresetCard.ui（情绪预设编辑器）
"""
import json
import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QWidget,
)

from UI.Viewer.Ui_SettingsView import Ui_SettingsView
from UI.SubWidgets.Ui_EmotionPresetEditor import Ui_EmotionPresetEditor

_EMO_NAMES = ["高兴", "愤怒", "悲伤", "恐惧", "反感", "低落", "惊讶", "平静"]
_REF_EMOTIONS_JSON = str(
    Path(__file__).parent.parent / "Skills" / "Dubbing" / "Refrence" / "refrence_emotions.json")


# =========================================================================
#  数据层
# =========================================================================

def _load_presets() -> list[dict]:
    if os.path.isfile(_REF_EMOTIONS_JSON):
        try:
            with open(_REF_EMOTIONS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else data.get("presets", [])
        except Exception:
            pass
    return []


def _save_presets(presets: list[dict]) -> None:
    os.makedirs(os.path.dirname(_REF_EMOTIONS_JSON), exist_ok=True)
    try:
        with open(_REF_EMOTIONS_JSON, "w", encoding="utf-8") as f:
            json.dump(presets, f, indent=4, ensure_ascii=False)
    except OSError:
        pass


# =========================================================================
#  EmotionPresetRow（数据行）
# =========================================================================

class EmotionPresetRow(QFrame):
    deleted = Signal(object)
    changed = Signal()

    def __init__(self, preset: dict, parent=None) -> None:
        super().__init__(parent)
        self._spins: list[QDoubleSpinBox] = []
        self.setStyleSheet(
            "QFrame { border: 1px solid #ddd; border-radius: 3px; padding: 4px; }")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(3)

        self._name_edit = QLineEdit(preset.get("name", ""))
        self._name_edit.setFixedWidth(80)
        self._name_edit.setStyleSheet("font-size: 12px; padding: 2px 4px;")
        self._name_edit.textChanged.connect(lambda: self.changed.emit())
        layout.addWidget(self._name_edit)

        vec = preset.get("vector", [0] * 8)
        for i in range(8):
            spin = QDoubleSpinBox()
            spin.setRange(0.0, 1.0)
            spin.setSingleStep(0.05)
            spin.setDecimals(2)
            spin.setValue(float(vec[i]) if i < len(vec) else 0.0)
            spin.setFixedWidth(52)
            spin.setStyleSheet("font-size: 11px; padding: 1px 2px;")
            spin.valueChanged.connect(lambda: self.changed.emit())
            spin.valueChanged.connect(self._update_sum)
            self._spins.append(spin)
            layout.addWidget(spin)

        layout.addSpacing(4)
        self._sum_label = QLabel()
        self._sum_label.setFixedWidth(36)
        self._sum_label.setStyleSheet(
            "font-size: 11px; font-weight: bold; border: none;")
        layout.addWidget(self._sum_label)
        self._update_sum()

        del_btn = QPushButton("\U0001F5D1")
        del_btn.setFixedSize(24, 24)
        del_btn.setToolTip("删除")
        del_btn.setStyleSheet(
            "QPushButton { font-size: 12px; color: #c0392b; background: #fdf2f2; "
            "border: 1px solid #e6b0b0; border-radius: 3px; }"
            "QPushButton:hover { background: #f5c6c6; }")
        del_btn.clicked.connect(lambda: self.deleted.emit(self))
        layout.addWidget(del_btn)

    def _update_sum(self) -> None:
        total = sum(s.value() for s in self._spins)
        color = "#4caf50" if 0.95 <= total <= 1.05 else "#f44336"
        self._sum_label.setText(f"{total:.2f}")
        self._sum_label.setStyleSheet(
            f"font-size: 11px; font-weight: bold; color: {color}; border: none;")

    def to_dict(self) -> dict:
        return {
            "name": self._name_edit.text().strip(),
            "vector": [round(s.value(), 2) for s in self._spins],
        }

    def is_valid(self) -> bool:
        total = sum(s.value() for s in self._spins)
        return 0.95 <= total <= 1.05 and bool(self._name_edit.text().strip())


# =========================================================================
#  EmotionPresetCard（情绪预设卡片）
# =========================================================================

class EmotionPresetCard(QFrame, Ui_EmotionPresetEditor):
    """情绪预设编辑器卡片：标题 + 按钮 + 表头 + 预设行列表。

    独立维护自己的 dirty / save / restore 状态。
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)

        # 固定表头（插入在标题行和滚动区之间，不随列表滚动）
        self._build_header()

        self._saved_snapshot = None
        self._dirty = False

        orange_btn = (
            "QPushButton { font-size: 12px; min-width: 48px; padding: 4px 10px; "
            "color: #e67e22; background: #fff3e0; border: 1px solid #f0c78e; "
            "border-radius: 4px; }"
            "QPushButton:hover { background: #ffe0b2; }"
            "QPushButton:pressed { background: #ffcc80; }")
        for btn in (self.saveBtn, self.restoreBtn, self.addPresetBtn):
            btn.setStyleSheet(orange_btn)

        self.saveBtn.clicked.connect(self._on_save)
        self.restoreBtn.clicked.connect(self._on_restore)
        self.addPresetBtn.clicked.connect(self._on_add_preset)

        self._load_presets_to_ui()
        self._saved_snapshot = self._collect_presets()
        self._update_buttons()

    def _build_header(self) -> None:
        """表头——放入滚动区内与数据行共用容器，保证对齐。"""
        header = QFrame()
        header.setStyleSheet(
            "QFrame { border: 1px solid transparent; padding: 4px 4px 2px 4px; }"
            "QLabel { font-size: 13px; color: #888; }")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(4, 2, 4, 2)
        hl.setSpacing(3)
        ph = QLabel()
        ph.setFixedWidth(80)
        hl.addWidget(ph)
        for name in _EMO_NAMES:
            lbl = QLabel(name)
            lbl.setFixedWidth(52)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hl.addWidget(lbl)
        hl.addSpacing(4)
        s = QLabel()
        s.setFixedWidth(36)
        hl.addWidget(s)
        d = QLabel()
        d.setFixedWidth(24)
        hl.addWidget(d)
        self.presetLayout.addWidget(header)

    def _load_presets_to_ui(self) -> None:
        self._clear_rows()
        for p in _load_presets():
            self._add_row(p)
        self.presetLayout.addStretch()

    def _clear_rows(self) -> None:
        while self.presetLayout.count() > 1:
            idx = self.presetLayout.count() - 1
            item = self.presetLayout.takeAt(idx)
            if item.widget():
                item.widget().deleteLater()

    def _add_row(self, preset: dict) -> None:
        row = EmotionPresetRow(preset)
        row.deleted.connect(self._on_delete_row)
        row.changed.connect(self._mark_dirty)
        idx = self.presetLayout.count()
        if idx > 0 and self.presetLayout.itemAt(idx - 1).spacerItem() is not None:
            idx -= 1
        self.presetLayout.insertWidget(idx, row)

    def _on_add_preset(self) -> None:
        self._add_row({"name": "新预设", "vector": [0]*7 + [1.0]})
        self._mark_dirty()

    def _on_delete_row(self, row: EmotionPresetRow) -> None:
        row.deleteLater()
        self._mark_dirty()

    def _mark_dirty(self) -> None:
        self._dirty = True
        self._update_buttons()

    def _on_save(self) -> None:
        self._saved_snapshot = self._collect_presets()
        _save_presets(self._saved_snapshot)
        self._dirty = False
        self._update_buttons()

    def _on_restore(self) -> None:
        if self._saved_snapshot is None:
            return
        self._clear_rows()
        for p in self._saved_snapshot:
            self._add_row(dict(p))
        self.presetLayout.addStretch()
        self._dirty = False
        self._update_buttons()

    def _collect_presets(self) -> list[dict]:
        presets = []
        for i in range(self.presetLayout.count()):
            w = self.presetLayout.itemAt(i).widget()
            if isinstance(w, EmotionPresetRow) and w.is_valid():
                presets.append(w.to_dict())
        return presets

    def _update_buttons(self) -> None:
        self.saveBtn.setEnabled(self._dirty)
        self.restoreBtn.setEnabled(self._dirty)


# =========================================================================
#  SettingsViewer（主面板）
# =========================================================================

class SettingsViewer(QWidget, Ui_SettingsView):
    """功能设置面板：侧边栏 + 动态卡片区。"""

    # 栏目定义: (显示名, 卡片构造器)
    CATEGORIES: list[tuple[str, type]] = [
        ("文字配音", EmotionPresetCard),
    ]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)

        # pyside6-uic 不编译多行 stylesheet，手动补上
        self.sidebar.setStyleSheet("""
            QWidget#sidebar { background: #e8e8e8; }
            QLabel#sidebarTitle { background: #dcdcdc; color: #333; padding: 14px 20px; border-bottom: 1px solid #ccc; }
            QListWidget { border: none; background: #f0f0f0; outline: none; }
            QListWidget::item { padding: 10px 20px; color: #444; }
            QListWidget::item:selected { background: #c0c0c0; color: #111; font-weight: bold; }
            QListWidget::item:hover:!selected { background: #e2e2e2; }
        """)
        self.cardContainer.setStyleSheet("background: #ffffff;")

        self.cardLayout.addStretch()  # 卡片从上往下排列，底部留白

        self._cards: list[QWidget] = []
        self._current_card: QWidget | None = None

        self.categoryList.currentRowChanged.connect(self._on_category_changed)

        # 加载栏目
        for name, _ in self.CATEGORIES:
            self.categoryList.addItem(name)
        self.categoryList.setCurrentRow(0)

    def _on_category_changed(self, index: int) -> None:
        if index < 0 or index >= len(self.CATEGORIES):
            return
        # 懒加载卡片（插入在 stretch 之前）
        while len(self._cards) <= index:
            self._cards.append(None)
        if self._cards[index] is None:
            card_cls = self.CATEGORIES[index][1]
            self._cards[index] = card_cls()
            # stretch 在最后，插入到它前面
            cnt = self.cardLayout.count()
            self.cardLayout.insertWidget(cnt - 1, self._cards[index])
            self._cards[index].hide()

        # 切换显示
        if self._current_card:
            self._current_card.hide()
        self._current_card = self._cards[index]
        self._current_card.show()
