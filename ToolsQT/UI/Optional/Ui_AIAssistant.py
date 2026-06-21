# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_AIAssistant.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLineEdit, QPushButton,
    QSizePolicy, QTextEdit, QVBoxLayout, QWidget)

class Ui_AIAssistant(object):
    def setupUi(self, AIAssistant):
        if not AIAssistant.objectName():
            AIAssistant.setObjectName(u"AIAssistant")
        AIAssistant.resize(500, 600)
        self.verticalLayout = QVBoxLayout(AIAssistant)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(0, 0, 0, 0)
        self.replyTextEdit = QTextEdit(AIAssistant)
        self.replyTextEdit.setObjectName(u"replyTextEdit")
        self.replyTextEdit.setReadOnly(True)

        self.verticalLayout.addWidget(self.replyTextEdit)

        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.inputLineEdit = QLineEdit(AIAssistant)
        self.inputLineEdit.setObjectName(u"inputLineEdit")
        self.inputLineEdit.setMinimumSize(QSize(0, 36))

        self.horizontalLayout.addWidget(self.inputLineEdit)

        self.sendButton = QPushButton(AIAssistant)
        self.sendButton.setObjectName(u"sendButton")
        self.sendButton.setMinimumSize(QSize(80, 36))

        self.horizontalLayout.addWidget(self.sendButton)


        self.verticalLayout.addLayout(self.horizontalLayout)


        self.retranslateUi(AIAssistant)

        QMetaObject.connectSlotsByName(AIAssistant)
    # setupUi

    def retranslateUi(self, AIAssistant):
        self.replyTextEdit.setPlaceholderText(QCoreApplication.translate("AIAssistant", u"Claude \u7684\u56de\u590d\u5c06\u663e\u793a\u5728\u8fd9\u91cc...", None))
        self.replyTextEdit.setStyleSheet(QCoreApplication.translate("AIAssistant", u"font-size: 14px; padding: 8px;", None))
        self.inputLineEdit.setPlaceholderText(QCoreApplication.translate("AIAssistant", u"\u8f93\u5165\u4f60\u60f3\u95ee\u7684\u5185\u5bb9\uff0c\u6309\u56de\u8f66\u53d1\u9001...", None))
        self.inputLineEdit.setStyleSheet(QCoreApplication.translate("AIAssistant", u"font-size: 14px; padding: 4px 8px;", None))
        self.sendButton.setStyleSheet(QCoreApplication.translate("AIAssistant", u"font-size: 14px; font-weight: bold;", None))
        self.sendButton.setText(QCoreApplication.translate("AIAssistant", u"\u53d1\u9001", None))
        pass
    # retranslateUi

