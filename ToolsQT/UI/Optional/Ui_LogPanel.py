# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_LogPanel.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QPlainTextEdit, QSizePolicy, QVBoxLayout,
    QWidget)

class Ui_LogPanel(object):
    def setupUi(self, LogPanel):
        if not LogPanel.objectName():
            LogPanel.setObjectName(u"LogPanel")
        LogPanel.resize(800, 200)
        self.logLayout = QVBoxLayout(LogPanel)
        self.logLayout.setObjectName(u"logLayout")
        self.logLayout.setContentsMargins(0, 0, 0, 0)
        self.logEdit = QPlainTextEdit(LogPanel)
        self.logEdit.setObjectName(u"logEdit")
        self.logEdit.setReadOnly(True)
        self.logEdit.setMaximumHeight(200)

        self.logLayout.addWidget(self.logEdit)


        self.retranslateUi(LogPanel)

        QMetaObject.connectSlotsByName(LogPanel)
    # setupUi

    def retranslateUi(self, LogPanel):
        self.logEdit.setPlaceholderText(QCoreApplication.translate("LogPanel", u"\u65e5\u5fd7\u8f93\u51fa...", None))
        self.logEdit.setStyleSheet(QCoreApplication.translate("LogPanel", u"font-size: 12px; padding: 4px 8px;", None))
        pass
    # retranslateUi

