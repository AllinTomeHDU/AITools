# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'CompleteAudioProcessing.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QLabel, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_CompleteAudioProcessing(object):
    def setupUi(self, CompleteAudioProcessing):
        if not CompleteAudioProcessing.objectName():
            CompleteAudioProcessing.setObjectName(u"CompleteAudioProcessing")
        self.editorLayout = QVBoxLayout(CompleteAudioProcessing)
        self.editorLayout.setSpacing(0)
        self.editorLayout.setObjectName(u"editorLayout")
        self.editorLayout.setContentsMargins(0, 0, 0, 8)
        self.headerLabel = QLabel(CompleteAudioProcessing)
        self.headerLabel.setObjectName(u"headerLabel")
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.headerLabel.setFont(font)

        self.editorLayout.addWidget(self.headerLabel)

        self.audioList = QVBoxLayout()
        self.audioList.setSpacing(2)
        self.audioList.setObjectName(u"audioList")
        self.audioList.setContentsMargins(8, 0, 8, 0)

        self.editorLayout.addLayout(self.audioList)


        self.retranslateUi(CompleteAudioProcessing)

        QMetaObject.connectSlotsByName(CompleteAudioProcessing)
    # setupUi

    def retranslateUi(self, CompleteAudioProcessing):
        CompleteAudioProcessing.setStyleSheet(QCoreApplication.translate("CompleteAudioProcessing", u"QFrame#CompleteAudioProcessing { border: 1px solid #e0e0e0; border-radius: 6px; }", None))
        self.headerLabel.setStyleSheet(QCoreApplication.translate("CompleteAudioProcessing", u"color: #555; padding: 5px 8px 5px 8px;", None))
        self.headerLabel.setText(QCoreApplication.translate("CompleteAudioProcessing", u"\u5b8c\u6574\u97f3\u9891\u5904\u7406", None))
    # retranslateUi

