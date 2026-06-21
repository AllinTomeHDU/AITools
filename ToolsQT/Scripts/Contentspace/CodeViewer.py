"""
CodeViewer — 代码查看视图：只读 QTextEdit + 语法高亮。
"""

import os
from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget

from UI.Viewer.Ui_CodeView import Ui_CodeViewer
from Scripts.Extention.CodeUtils import CodeHighlighter
from Scripts.ProjectManager import read_text_file


class CodeViewer(QWidget, Ui_CodeViewer):
    """代码查看视图：只读、语法高亮。"""

    @property
    def current_path(self) -> str:
        return self._path

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)
        self._path: str = ""
        self._mtime: float = 0.0
        self._highlighter: CodeHighlighter | None = None

        self.viewer.setFont(QFont("Consolas, Courier New, monospace", 12))
        self.viewer.document().setDocumentMargin(10)

    def open_file(self, path: str) -> None:
        self._path = path
        ext = Path(path).suffix.lower()
        self.viewer.setPlainText(read_text_file(path))
        self._mtime = os.path.getmtime(path)
        if self._highlighter is not None:
            self._highlighter.deleteLater()
        self._highlighter = CodeHighlighter(self.viewer.document(), ext)

    def tick(self) -> bool:
        if not self._path or not os.path.isfile(self._path):
            return False
        try:
            mtime = os.path.getmtime(self._path)
        except OSError:
            return False
        if mtime == self._mtime:
            return False
        self.viewer.setPlainText(read_text_file(self._path))
        self._mtime = mtime
        return True
