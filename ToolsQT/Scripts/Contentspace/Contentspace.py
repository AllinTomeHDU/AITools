"""
Contentspace — 动态内容区协调器。

根据文件类型在四个视图中切换：
  Page 0: TextEditor    — 文本编辑 + 自动保存 + JSON 高亮
  Page 1: CodeViewer    — 代码查看 + 语法高亮
  Page 2: MediaViewer   — 视频/音频播放
  Page 3: DubbingViewer— 配音脚本卡片列表
"""

import json
import os

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QPushButton,
    QWidget as _QWidget,
)

from UI.Ui_Contentspace import Ui_Contentspace
from Scripts.Extention.CodeUtils import (
    TEXT_EXTENSIONS,
    is_code_file,
    is_media_file,
)
from .TextViewer import TextEditor
from .CodeViewer import CodeViewer
from .MediaViewer import MediaViewer
from .DubbingViewer import DubbingViewer
from .SettingsViewer import SettingsViewer


class Contentspace(_QWidget, Ui_Contentspace):
    """根据文件类型自动切换编辑 / 查看 / 播放 / 脚本卡片视图。"""

    dubbing_requested = Signal(str, str)
    file_opened = Signal(str)
    generate_dubbing_clicked = Signal(str)  # 当前配音脚本路径
    segment_regenerate = Signal(str, int)   # (script_path, seg_id) — 单段重生成
    tts_preload_toggle = Signal(bool)       # True=激活预加载, False=取消

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self.btnOptimizeText.deleteLater()  # 未使用的按钮，立即销毁

        # ---- 视图模块 ------------------------------------------------------
        self._text = TextEditor()
        self._code = CodeViewer()
        self._media = MediaViewer()
        self._script = DubbingViewer()
        self._settings = SettingsViewer()

        # 替换 .ui 中的占位页面
        while self.contentStack.count():
            w = self.contentStack.widget(0)
            self.contentStack.removeWidget(w)
            w.deleteLater()
        self.contentStack.addWidget(self._text)     # Page 0
        self.contentStack.addWidget(self._code)     # Page 1
        self.contentStack.addWidget(self._media)    # Page 2
        self.contentStack.addWidget(self._script)   # Page 3
        self.contentStack.addWidget(self._settings) # Page 4

        # 兼容外部引用（旧 .ui 中的 textEditor 已被删除，重定向到新实例）
        self.textEditor = self._text.editor

        # ---- 文本工具栏 ---------------------------------------------------
        self.textToolbar.hide()

        # 合并后的「文字配音」按钮
        self.btnDubbing = QPushButton("🎙 文字配音")
        self.btnDubbing.setCursor(Qt.PointingHandCursor)
        self.btnDubbing.setToolTip(
            "生成配音脚本\n长按 2 秒：预加载 TTS 模型，再点击则生成配音音频")
        self.btnDubbing.setStyleSheet(
            "QPushButton { font-size: 12px; padding: 4px 10px; }"
            "QPushButton:disabled { color: #999; }")
        self.btnDubbing.clicked.connect(self._on_dubbing_btn_clicked)
        # 长按检测
        self._preload_timer = QTimer(self)
        self._preload_timer.setSingleShot(True)
        self._preload_timer.setInterval(2000)
        self._preload_timer.timeout.connect(self._on_preload_triggered)
        self._preload_active = False
        self._long_press_triggered = False
        self.btnDubbing.pressed.connect(self._on_gen_btn_pressed)
        self.btnDubbing.released.connect(self._on_gen_btn_released)

        # 移除 UI 文件中旧的 btnAnalyzeText（不再使用）
        self.btnAnalyzeText.deleteLater()
        self.toolbarLayout.insertWidget(0, self.btnDubbing)

        # 视图切换下拉框（始终向下展开，选中项自动置顶）
        self._dubbing_combo = QComboBox()
        self._dubbing_combo.setMinimumWidth(140)
        self._dubbing_combo.setMaxVisibleItems(5)
        self._dubbing_combo.setStyleSheet("font-size: 12px;")
        self._dubbing_combo.activated.connect(self._on_combo_changed)
        self.toolbarLayout.addWidget(self._dubbing_combo)

        # 连接 DubbingViewer 的单段重生成信号
        self._script.segment_regenerate_requested.connect(
            self._on_segment_regenerate)

        # ---- 状态 ---------------------------------------------------------
        self._project_dir: str = ""

    # ===================================================================
    #  对外
    # ===================================================================

    @property
    def widget(self):
        return self

    def open_file(self, path: str) -> None:
        ext = os.path.splitext(path)[1].lower()
        if is_media_file(ext):
            self._show_media(path)
        elif is_code_file(ext):
            self._show_code(path)
        else:
            self._show_text(path)
        self.file_opened.emit(path)

    def refresh_script_view(self) -> None:
        """如果正在显示配音脚本视图，则重新加载卡片（用于角色筛选变更后刷新）。"""
        if self.contentStack.currentIndex() == 3 and self._script.script_path:
            self._script.load_script(self._script.script_path)

    def update_script_audio(self, seg_id, audio_path: str) -> None:
        """逐段更新配音脚本卡片的音频状态（无需全量重建）。"""
        if self.contentStack.currentIndex() == 3:
            self._script.update_segment_audio(seg_id, audio_path)

    def set_script_character_data(self, colors: dict[str, str], enabled: dict[str, bool]) -> None:
        """向 DubbingViewer 注入角色数据缓存，避免其重复读磁盘。"""
        self._script.set_character_data(colors, enabled)

    def show_dubbing_script(self, script_path: str) -> None:
        """配音脚本生成完成 → 刷新下拉框并切换到 DubbingView。"""
        if self._text.current_path:
            self._refresh_combo()
        count = self._script.load_script(script_path)
        if count > 0:
            self.contentStack.setCurrentIndex(3)
            for i in range(self._dubbing_combo.count()):
                if self._dubbing_combo.itemData(i) == script_path:
                    self._dubbing_combo.setCurrentIndex(i)

    def show_settings(self) -> None:
        """切换到功能设置页面。"""
        self.textToolbar.hide()
        self._dubbing_combo.hide()
        self.contentStack.setCurrentIndex(4)

    def tick(self) -> None:
        page = self.contentStack.currentIndex()
        if page == 0:
            self._text.tick()
        elif page == 1:
            self._code.tick()

    # ===================================================================
    #  视图切换
    # ===================================================================

    def _show_text(self, path: str) -> None:
        self._text.open_file(path)
        ext = os.path.splitext(path)[1].lower()
        if ext in TEXT_EXTENSIONS:
            self.textToolbar.show()
            self._dubbing_combo.show()
            self._refresh_combo()
            # 如果已有配音脚本，优先显示 DubbingView
            if self._dubbing_combo.count() > 1:
                self._dubbing_combo.setCurrentIndex(1)
                self._on_combo_changed(1)
            else:
                self._dubbing_combo.setCurrentIndex(0)
                self.contentStack.setCurrentIndex(0)
        else:
            self.textToolbar.hide()
            self._dubbing_combo.hide()
            self.contentStack.setCurrentIndex(0)

    def _show_code(self, path: str) -> None:
        self.textToolbar.hide()
        self._dubbing_combo.hide()
        self._code.open_file(path)
        self.contentStack.setCurrentIndex(1)

    def _show_media(self, path: str) -> None:
        self.textToolbar.hide()
        self._dubbing_combo.hide()
        self._media.open_file(path)
        self.contentStack.setCurrentIndex(2)

    def hideEvent(self, event) -> None:
        self._media.pause()
        super().hideEvent(event)

    # ===================================================================
    #  文本工具栏
    # ===================================================================

    def _on_dubbing_btn_clicked(self) -> None:
        """统一按钮点击：根据 TTS 模型预加载状态分发行为。"""
        if self._preload_active:
            # 模型已预加载 → 生成配音
            if self.contentStack.currentIndex() == 3 and self._script.script_path:
                self.generate_dubbing_clicked.emit(self._script.script_path)
        else:
            # 普通模式 → 生成配音脚本
            if self._text.current_path:
                self.dubbing_requested.emit(self._text.text(), self._text.current_path)

    def _on_segment_regenerate(self, script_path: str, seg_id: int) -> None:
        """单段 TTS 重生成 → 向上转发。"""
        self.segment_regenerate.emit(script_path, seg_id)

    # ---- 长按预加载 TTS 模型 ---------------------------------------------

    def _on_gen_btn_pressed(self) -> None:
        """按钮按下 → 启动 2 秒长按计时器。"""
        if not self.btnDubbing.isEnabled():
            return
        self._long_press_triggered = False
        self._preload_timer.start()

    def _on_gen_btn_released(self) -> None:
        """按钮松开 → 停止长按计时器。"""
        self._preload_timer.stop()

    def _on_preload_triggered(self) -> None:
        """长按 2 秒触发 → 切换 TTS 模型预加载状态。"""
        self._long_press_triggered = True
        self._preload_active = not self._preload_active
        self._update_preload_button()
        self.tts_preload_toggle.emit(self._preload_active)

    def _update_preload_button(self) -> None:
        """根据预加载状态更新按钮样式。"""
        if self._preload_active:
            self.btnDubbing.setText("⏳ 模型加载中…")
            self.btnDubbing.setEnabled(False)
            self.btnDubbing.setToolTip("模型加载中…加载完成后点击生成配音音频\n长按 2 秒：卸载模型")
            self.btnDubbing.setStyleSheet(
                "QPushButton { font-size: 12px; padding: 4px 10px;"
                "  background: #fff3e0; color: #e65100;"
                "  border: 1px solid #ffcc80; border-radius: 4px; }"
                "QPushButton:disabled { color: #bf360c; }")
        else:
            self.btnDubbing.setEnabled(True)
            self.btnDubbing.setText("🎙 文字配音")
            self.btnDubbing.setToolTip(
                "生成配音脚本\n长按 2 秒：预加载 TTS 模型，再点击则生成配音音频")
            self.btnDubbing.setStyleSheet(
                "QPushButton { font-size: 12px; padding: 4px 10px; }"
                "QPushButton:disabled { color: #999; }")
            from Scripts.Skills.Dubbing.DubbingCard import DubbingScriptCard
            DubbingScriptCard.update_time_enabled = False
            self.refresh_script_view()

    def set_preload_ready(self) -> None:
        """由 MainWindow 调用：daemon 就绪后更新按钮为就绪状态。"""
        self._preload_active = True
        self.btnDubbing.setEnabled(True)
        self.btnDubbing.setText("🎙 生成配音")
        from Scripts.Skills.Dubbing.DubbingCard import DubbingScriptCard
        DubbingScriptCard.update_time_enabled = True
        self.refresh_script_view()
        self.btnDubbing.setToolTip("点击生成配音音频\n长按 2 秒：卸载模型，恢复生成配音脚本")
        self.btnDubbing.setStyleSheet(
            "QPushButton { font-size: 12px; padding: 4px 10px;"
            "  background: #e8f5e9; color: #2e7d32;"
            "  border: 1px solid #81c784; border-radius: 4px; }"
            "QPushButton:hover { background: #c8e6c9; }"
            "QPushButton:disabled { color: #999; }")

    # ===================================================================
    #  项目目录 + 下拉框
    # ===================================================================

    def set_project_dir(self, path: str) -> None:
        self._project_dir = path

    def _refresh_combo(self) -> None:
        self._dubbing_combo.blockSignals(True)
        self._dubbing_combo.clear()
        self._dubbing_combo.addItem("📄 文本内容", "")
        self._dubbing_combo.setCurrentIndex(0)

        if not self._text.current_path or not self._project_dir:
            self._dubbing_combo.blockSignals(False)
            return

        records_path = os.path.join(self._project_dir, ".ai_project",
                                    "TextDubbingRecords.json")
        if not os.path.isfile(records_path):
            self._dubbing_combo.blockSignals(False)
            return

        try:
            with open(records_path, "r", encoding="utf-8") as f:
                records = json.load(f)
        except Exception:
            self._dubbing_combo.blockSignals(False)
            return

        rel = os.path.relpath(self._text.current_path, self._project_dir).replace("\\", "/")
        record = records.get(rel, {})
        script_name = record.get("dubbing_script", "")
        if script_name:
            script_path = os.path.join(self._project_dir, "DubbingScripts", script_name)
            if os.path.isfile(script_path):
                self._dubbing_combo.addItem("🎙 配音脚本", script_path)
        self._dubbing_combo.blockSignals(False)

    def _on_combo_changed(self, index: int) -> None:
        if index < 0:
            return
        script_path = self._dubbing_combo.currentData()
        if script_path:
            count = self._script.load_script(script_path)
            if count > 0:
                self.contentStack.setCurrentIndex(3)
        else:
            if self._text.current_path:
                self.contentStack.setCurrentIndex(0)

        # 选中的项移到列表顶部，下次打开下拉框时它在最上面
        if index > 0:
            text = self._dubbing_combo.itemText(index)
            data = self._dubbing_combo.itemData(index)
            self._dubbing_combo.blockSignals(True)
            self._dubbing_combo.removeItem(index)
            self._dubbing_combo.insertItem(0, text, data)
            self._dubbing_combo.setCurrentIndex(0)
            self._dubbing_combo.blockSignals(False)

    # textEditor 已在 __init__ 中重新绑定到 self._text._editor
    # contentStack 是 .ui 中的原始 QStackedWidget，页面已被替换
