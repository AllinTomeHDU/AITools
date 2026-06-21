"""LogPanel — 日志面板，继承 Ui_LogPanel。"""

from PySide6.QtWidgets import QWidget
from UI.Optional.Ui_LogPanel import Ui_LogPanel


class LogPanel(QWidget, Ui_LogPanel):
    """底部日志输出面板。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setupUi(self)

    def info(self, text: str) -> None:
        self.logEdit.appendPlainText(f"ℹ {text}")

    def success(self, text: str) -> None:
        self.logEdit.appendPlainText(f"✅ {text}")

    def error(self, text: str) -> None:
        self.logEdit.appendPlainText(f"❌ {text}")
