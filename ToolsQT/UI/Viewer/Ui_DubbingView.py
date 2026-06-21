# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_DubbingView.ui'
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
from PySide6.QtWidgets import (QApplication, QScrollArea, QSizePolicy, QVBoxLayout,
    QWidget)
class Ui_DubbingViewer(object):
    def setupUi(self, DubbingViewer):
        if not DubbingViewer.objectName():
            DubbingViewer.setObjectName(u"DubbingViewer")
        self.scriptLayout = QVBoxLayout(DubbingViewer)
        self.scriptLayout.setSpacing(0)
        self.scriptLayout.setObjectName(u"scriptLayout")
        self.scriptLayout.setContentsMargins(0, 0, 0, 0)
        self.scrollArea = QScrollArea(DubbingViewer)
        self.scrollArea.setObjectName(u"scrollArea")
        self.scrollArea.setWidgetResizable(True)
        self.cardContainer = QWidget()
        self.cardContainer.setObjectName(u"cardContainer")
        self.cardLayout = QVBoxLayout(self.cardContainer)
        self.cardLayout.setSpacing(4)
        self.cardLayout.setObjectName(u"cardLayout")
        self.cardLayout.setContentsMargins(8, 8, 8, 8)
        self.scrollArea.setWidget(self.cardContainer)

        self.scriptLayout.addWidget(self.scrollArea)


        self.retranslateUi(DubbingViewer)

        QMetaObject.connectSlotsByName(DubbingViewer)
    # setupUi

    def retranslateUi(self, DubbingViewer):
        DubbingViewer.setStyleSheet(QCoreApplication.translate("DubbingViewer", u"background: palette(base);", None))
        self.scrollArea.setStyleSheet(QCoreApplication.translate("DubbingViewer", u"border: none;", None))
        self.cardContainer.setStyleSheet(QCoreApplication.translate("DubbingViewer", u"background: transparent;", None))
    # retranslateUi

