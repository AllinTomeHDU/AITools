# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_CodeView.ui'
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
from PySide6.QtWidgets import (QApplication, QSizePolicy, QTextEdit, QVBoxLayout,
    QWidget)
class Ui_CodeViewer(object):
    def setupUi(self, CodeViewer):
        if not CodeViewer.objectName():
            CodeViewer.setObjectName(u"CodeViewer")
        self.codeLayout = QVBoxLayout(CodeViewer)
        self.codeLayout.setSpacing(0)
        self.codeLayout.setObjectName(u"codeLayout")
        self.codeLayout.setContentsMargins(0, 0, 0, 0)
        self.viewer = QTextEdit(CodeViewer)
        self.viewer.setObjectName(u"viewer")
        self.viewer.setReadOnly(True)

        self.codeLayout.addWidget(self.viewer)


        self.retranslateUi(CodeViewer)

        QMetaObject.connectSlotsByName(CodeViewer)
    # setupUi

    def retranslateUi(self, CodeViewer):
        pass
    # retranslateUi

