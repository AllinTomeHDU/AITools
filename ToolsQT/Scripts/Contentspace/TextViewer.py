"""
TextViewer — 文本编辑视图：QTextEdit + 自动保存 + JSON/Markdown 高亮。
"""

import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QPushButton, QWidget

from UI.Viewer.Ui_TextView import Ui_TextEditor
from Scripts.Extention.CodeUtils import TEXT_EXTENSIONS
from Scripts.Extention.JsonUtils import JsonHighlighter
from Scripts.ProjectManager import read_text_file, write_text_file

_MD_EXTS = {".md", ".markdown"}


class TextEditor(QWidget, Ui_TextEditor):
    """文本编辑视图：可读写、自动保存、JSON/Markdown 语法高亮。"""

    @property
    def current_path(self) -> str:
        return self._path

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._path: str = ""
        self._mtime: float = 0.0
        self._loading: bool = False
        self._json_highlighter: JsonHighlighter | None = None
        self._md_highlighter = None
        self._md_preview_mode = False
        self._md_source_text: str = ""

        # 字体 + 边距
        self.editor.setFont(QFont("Microsoft YaHei, Segoe UI, sans-serif", 12))
        self.editor.document().setDocumentMargin(10)

        # Markdown 预览/编辑切换按钮
        self._md_btn = QPushButton("📄 预览")
        self._md_btn.setFixedHeight(24)
        self._md_btn.setCursor(Qt.PointingHandCursor)
        self._md_btn.setStyleSheet(
            "QPushButton { font-size: 11px; padding: 1px 10px;"
            "  background: #e8f5e9; border: 1px solid #81c784;"
            "  color: #2e7d32; border-radius: 3px; }"
            "QPushButton:hover { background: #c8e6c9; }")
        self._md_btn.clicked.connect(self._toggle_md_preview)
        self._md_btn.hide()
        self.textLayout.insertWidget(0, self._md_btn)

        # 自动保存
        self._auto_save_timer = QTimer(self)
        self._auto_save_timer.setSingleShot(True)
        self._auto_save_timer.setInterval(2000)
        self._auto_save_timer.timeout.connect(self._auto_save)
        self.editor.textChanged.connect(self._on_text_changed)

    # ------------------------------------------------------------------
    #  文件 IO
    # ------------------------------------------------------------------

    def open_file(self, path: str) -> None:
        self._path = path
        self._loading = True
        self._md_source_text = read_text_file(path)
        self.editor.setPlainText(self._md_source_text)
        self._loading = False
        self._mtime = os.path.getmtime(path)
        self.editor.setFocus()

        ext = Path(path).suffix.lower()
        # JSON 高亮
        if ext == ".json":
            self._md_btn.hide()
            self._ensure_json_hl()
        # Markdown 高亮
        elif ext in _MD_EXTS:
            self._md_btn.show()
            self._ensure_md_hl()
            self._md_preview_mode = False
            self._md_btn.setText("📄 预览")
            self.editor.setReadOnly(False)
        else:
            self._md_btn.hide()
            if self._json_highlighter is not None:
                self._json_highlighter.setDocument(None)
            if self._md_highlighter is not None:
                self._md_highlighter.setDocument(None)

    def _ensure_json_hl(self) -> None:
        if self._json_highlighter is None:
            from Scripts.Extention.JsonUtils import JsonHighlighter
            self._json_highlighter = JsonHighlighter(self.editor.document())
        else:
            self._json_highlighter.setDocument(self.editor.document())
        if self._md_highlighter is not None:
            self._md_highlighter.setDocument(None)

    def _ensure_md_hl(self) -> None:
        if self._md_highlighter is None:
            from Scripts.Extention.MarkdownUtils import MarkdownHighlighter
            self._md_highlighter = MarkdownHighlighter(self.editor.document())
        else:
            self._md_highlighter.setDocument(self.editor.document())
        if self._json_highlighter is not None:
            self._json_highlighter.setDocument(None)

    def _toggle_md_preview(self) -> None:
        """切换 Markdown 编辑/预览模式。"""
        from Scripts.Extention.MarkdownUtils import md_to_html

        if self._md_preview_mode:
            # 切回编辑模式
            self.editor.setReadOnly(False)
            self._ensure_md_hl()
            self._loading = True
            self.editor.setPlainText(self._md_source_text)
            self._loading = False
            self._md_preview_mode = False
            self._md_btn.setText("📄 预览")
        else:
            # 切换到预览模式
            self._auto_save_timer.stop()  # 停止待处理的自动保存，防止在预览期间误触发
            self._md_source_text = self.editor.toPlainText()
            if self._md_highlighter is not None:
                self._md_highlighter.setDocument(None)
            # 立即将当前编辑内容写入磁盘，防止切换预览后源文件丢失修改
            if self._path and os.path.isfile(self._path):
                write_text_file(self._path, self._md_source_text)
                self._mtime = os.path.getmtime(self._path)
            html = md_to_html(self._md_source_text)
            preview_html = (
                '<div style="font-family: Microsoft YaHei, sans-serif; '
                'font-size: 14px; line-height: 1.8; max-width: 800px; '
                'padding: 20px; color: #333;">'
                f'{html}'
                '</div>'
            )
            self._loading = True
            self.editor.setHtml(preview_html)
            self._loading = False
            self.editor.setReadOnly(True)
            self._md_preview_mode = True
            self._md_btn.setText("✏ 编辑")

    def is_text_extension(self, ext: str) -> bool:
        return ext in TEXT_EXTENSIONS

    def text(self) -> str:
        if self._md_preview_mode:
            return self._md_source_text
        return self.editor.toPlainText()

    def clear(self) -> None:
        self.editor.clear()
        self._path = ""
        self._md_source_text = ""
        self._md_preview_mode = False

    # ------------------------------------------------------------------
    #  Tick
    # ------------------------------------------------------------------

    def tick(self) -> bool:
        if not self._path or not os.path.isfile(self._path):
            return False
        try:
            mtime = os.path.getmtime(self._path)
        except OSError:
            return False
        if mtime == self._mtime:
            return False
        self._loading = True
        self._md_source_text = read_text_file(self._path)
        if self._md_preview_mode:
            from Scripts.Extention.MarkdownUtils import md_to_html
            html = md_to_html(self._md_source_text)
            preview_html = (
                '<div style="font-family: Microsoft YaHei, sans-serif; '
                'font-size: 14px; line-height: 1.8; max-width: 800px; '
                'padding: 20px; color: #333;">'
                f'{html}'
                '</div>'
            )
            self.editor.setHtml(preview_html)
        else:
            self.editor.setPlainText(self._md_source_text)
        self._mtime = mtime
        self._loading = False
        return True

    # ------------------------------------------------------------------
    #  自动保存
    # ------------------------------------------------------------------

    def _on_text_changed(self) -> None:
        if self._loading or self._md_preview_mode:
            return
        if self._path:
            self._md_source_text = self.editor.toPlainText()
            self._auto_save_timer.start()

    def _auto_save(self) -> None:
        if not self._path or not os.path.isfile(self._path):
            return
        if self._md_preview_mode:
            return  # 预览模式下 editor 内是 HTML，toPlainText() 会丢失 Markdown 格式
        text = self.editor.toPlainText()
        if write_text_file(self._path, text):
            self._mtime = os.path.getmtime(self._path)
            self._md_source_text = text
