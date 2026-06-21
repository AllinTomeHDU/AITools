# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_FileSystem.ui'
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
from PySide6.QtWidgets import (QApplication, QHeaderView, QLabel, QSizePolicy,
    QTreeView, QVBoxLayout, QWidget)

class Ui_FileSystem(object):
    def setupUi(self, FileSystem):
        if not FileSystem.objectName():
            FileSystem.setObjectName(u"FileSystem")
        FileSystem.resize(200, 400)
        self.fsLayout = QVBoxLayout(FileSystem)
        self.fsLayout.setSpacing(0)
        self.fsLayout.setObjectName(u"fsLayout")
        self.fsLayout.setContentsMargins(0, 0, 0, 0)
        self.projectLabel = QLabel(FileSystem)
        self.projectLabel.setObjectName(u"projectLabel")
        self.projectLabel.setWordWrap(True)

        self.fsLayout.addWidget(self.projectLabel)

        self.fileTree = QTreeView(FileSystem)
        self.fileTree.setObjectName(u"fileTree")
        self.fileTree.setHeaderHidden(True)
        self.fileTree.setMinimumSize(QSize(150, 0))
        self.fileTree.setAnimated(True)
        self.fileTree.setContextMenuPolicy(Qt.CustomContextMenu)

        self.fsLayout.addWidget(self.fileTree)


        self.retranslateUi(FileSystem)

        QMetaObject.connectSlotsByName(FileSystem)
    # setupUi

    def retranslateUi(self, FileSystem):
        self.projectLabel.setText("")
        self.projectLabel.setStyleSheet(QCoreApplication.translate("FileSystem", u"font-weight: bold; font-size: 12px; padding: 6px 10px; background: palette(window); border-bottom: 1px solid palette(mid);", None))
        pass
    # retranslateUi

