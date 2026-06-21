# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'DubbingCharactersEditor.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
    QSizePolicy, QVBoxLayout, QWidget)

class Ui_DubbingCharactersEditor(object):
    def setupUi(self, DubbingCharactersEditor):
        if not DubbingCharactersEditor.objectName():
            DubbingCharactersEditor.setObjectName(u"DubbingCharactersEditor")
        self.editorLayout = QVBoxLayout(DubbingCharactersEditor)
        self.editorLayout.setSpacing(0)
        self.editorLayout.setObjectName(u"editorLayout")
        self.editorLayout.setContentsMargins(0, 0, 0, 8)
        self.headerLabel = QLabel(DubbingCharactersEditor)
        self.headerLabel.setObjectName(u"headerLabel")
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.headerLabel.setFont(font)

        self.editorLayout.addWidget(self.headerLabel)

        self.characterLayout = QVBoxLayout()
        self.characterLayout.setSpacing(0)
        self.characterLayout.setObjectName(u"characterLayout")
        self.characterLayout.setContentsMargins(8, 4, 8, 0)

        self.editorLayout.addLayout(self.characterLayout)

        self.buttonRow = QHBoxLayout()
        self.buttonRow.setSpacing(6)
        self.buttonRow.setObjectName(u"buttonRow")
        self.buttonRow.setContentsMargins(8, 8, 8, 4)

        self.editorLayout.addLayout(self.buttonRow)


        self.retranslateUi(DubbingCharactersEditor)

        QMetaObject.connectSlotsByName(DubbingCharactersEditor)
    # setupUi

    def retranslateUi(self, DubbingCharactersEditor):
        DubbingCharactersEditor.setStyleSheet(QCoreApplication.translate("DubbingCharactersEditor", u"QFrame#DubbingCharactersEditor { border: 1px solid #e0e0e0; border-radius: 6px; }", None))
        self.headerLabel.setStyleSheet(QCoreApplication.translate("DubbingCharactersEditor", u"color: #555; padding: 5px 8px 5px 8px;", None))
        self.headerLabel.setText(QCoreApplication.translate("DubbingCharactersEditor", u"\u89d2\u8272\u914d\u97f3", None))
    # retranslateUi

