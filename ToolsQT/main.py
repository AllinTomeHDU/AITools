"""
AITools - 模块化 AI 工具桌面应用。
入口文件，仅负责创建 QApplication 和 MainWindow。
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from Scripts.MainWindow import MainWindow


VERSION = "0.1"


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setOrganizationName("AITools")
    app.setApplicationName("AITools")
    app.setStyle("Fusion")
    # 修复 Windows 暗色主题下 QToolTip 全黑背景的问题
    # QPalette 比 setStyleSheet 更可靠，不受 Fusion 样式覆盖
    palette = app.palette()
    palette.setColor(QPalette.ToolTipBase, Qt.white)
    palette.setColor(QPalette.ToolTipText, QColor("#333"))
    app.setPalette(palette)

    window = MainWindow(version=VERSION)
    window.show()

    sys.exit(app.exec())
