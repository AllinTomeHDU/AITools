# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_Workspace.ui'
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
from PySide6.QtWidgets import (QApplication, QLabel, QScrollArea, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_WorkspacePanel(object):
    def setupUi(self, WorkspacePanel):
        if not WorkspacePanel.objectName():
            WorkspacePanel.setObjectName(u"WorkspacePanel")
        WorkspacePanel.resize(400, 600)
        self.workspaceLayout = QVBoxLayout(WorkspacePanel)
        self.workspaceLayout.setObjectName(u"workspaceLayout")
        self.workspaceLayout.setContentsMargins(4, 4, 4, 4)
        self.currentFileLabel = QLabel(WorkspacePanel)
        self.currentFileLabel.setObjectName(u"currentFileLabel")
        self.currentFileLabel.setWordWrap(True)

        self.workspaceLayout.addWidget(self.currentFileLabel)

        self.characterScroll = QScrollArea(WorkspacePanel)
        self.characterScroll.setObjectName(u"characterScroll")
        self.characterScroll.setWidgetResizable(True)
        self.characterContainer = QWidget()
        self.characterContainer.setObjectName(u"characterContainer")
        self.characterLayout = QVBoxLayout(self.characterContainer)
        self.characterLayout.setSpacing(6)
        self.characterLayout.setObjectName(u"characterLayout")
        self.characterLayout.setContentsMargins(0, 0, 0, 0)
        self.characterScroll.setWidget(self.characterContainer)

        self.workspaceLayout.addWidget(self.characterScroll)

        self.workspacePlaceholder = QLabel(WorkspacePanel)
        self.workspacePlaceholder.setObjectName(u"workspacePlaceholder")
        self.workspacePlaceholder.setAlignment(Qt.AlignCenter)

        self.workspaceLayout.addWidget(self.workspacePlaceholder)


        self.retranslateUi(WorkspacePanel)

        QMetaObject.connectSlotsByName(WorkspacePanel)
    # setupUi

    def retranslateUi(self, WorkspacePanel):
        self.currentFileLabel.setText("")
        self.currentFileLabel.setStyleSheet(QCoreApplication.translate("WorkspacePanel", u"font-weight: bold; font-size: 13px; padding: 4px;", None))
        self.characterScroll.setStyleSheet(QCoreApplication.translate("WorkspacePanel", u"border: none;", None))
        self.characterContainer.setStyleSheet(QCoreApplication.translate("WorkspacePanel", u"background: transparent;", None))
        self.workspacePlaceholder.setText(QCoreApplication.translate("WorkspacePanel", u"\u6253\u5f00\u6587\u672c\u6587\u4ef6\u540e\u70b9\u51fb\"\u6587\u672c\u5206\u6790\"\u5f00\u59cb", None))
        self.workspacePlaceholder.setStyleSheet(QCoreApplication.translate("WorkspacePanel", u"color: #888; font-size: 13px;", None))
        pass
    # retranslateUi

