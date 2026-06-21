# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'SettingsView.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QScrollArea, QSizePolicy, QVBoxLayout,
    QWidget)

class Ui_SettingsView(object):
    def setupUi(self, SettingsView):
        if not SettingsView.objectName():
            SettingsView.setObjectName(u"SettingsView")
        SettingsView.resize(800, 500)
        self.rootLayout = QHBoxLayout(SettingsView)
        self.rootLayout.setSpacing(0)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(0, 0, 0, 0)
        self.sidebar = QWidget(SettingsView)
        self.sidebar.setObjectName(u"sidebar")
        self.sidebar.setMinimumSize(QSize(170, 0))
        self.sidebar.setMaximumSize(QSize(170, 16777215))
        self.sidebarLayout = QVBoxLayout(self.sidebar)
        self.sidebarLayout.setSpacing(0)
        self.sidebarLayout.setObjectName(u"sidebarLayout")
        self.sidebarLayout.setContentsMargins(0, 0, 0, 0)
        self.sidebarTitle = QLabel(self.sidebar)
        self.sidebarTitle.setObjectName(u"sidebarTitle")
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        self.sidebarTitle.setFont(font)

        self.sidebarLayout.addWidget(self.sidebarTitle)

        self.categoryList = QListWidget(self.sidebar)
        self.categoryList.setObjectName(u"categoryList")
        font1 = QFont()
        font1.setFamilies([u"\u5b8b\u4f53"])
        font1.setPointSize(16)
        font1.setItalic(False)
        self.categoryList.setFont(font1)

        self.sidebarLayout.addWidget(self.categoryList)


        self.rootLayout.addWidget(self.sidebar)

        self.cardScroll = QScrollArea(SettingsView)
        self.cardScroll.setObjectName(u"cardScroll")
        self.cardScroll.setWidgetResizable(True)
        self.cardContainer = QWidget()
        self.cardContainer.setObjectName(u"cardContainer")
        self.cardLayout = QVBoxLayout(self.cardContainer)
        self.cardLayout.setSpacing(12)
        self.cardLayout.setObjectName(u"cardLayout")
        self.cardLayout.setContentsMargins(12, 12, 12, 12)
        self.cardScroll.setWidget(self.cardContainer)

        self.rootLayout.addWidget(self.cardScroll)


        self.retranslateUi(SettingsView)

        QMetaObject.connectSlotsByName(SettingsView)
    # setupUi

    def retranslateUi(self, SettingsView):
        self.sidebarTitle.setText(QCoreApplication.translate("SettingsView", u"\u529f\u80fd\u8bbe\u7f6e", None))
        pass
    # retranslateUi

