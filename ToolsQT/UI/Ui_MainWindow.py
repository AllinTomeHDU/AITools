# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_MainWindow.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QMainWindow, QMenu, QMenuBar,
    QSizePolicy, QStatusBar, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1920, 1080)
        self.actionAI_Asister = QAction(MainWindow)
        self.actionAI_Asister.setObjectName(u"actionAI_Asister")
        self.actionAI_Asister.setCheckable(True)
        self.actionEditorSettings = QAction(MainWindow)
        self.actionEditorSettings.setObjectName(u"actionEditorSettings")
        self.actionProjectSettings = QAction(MainWindow)
        self.actionProjectSettings.setObjectName(u"actionProjectSettings")
        self.actionProject = QAction(MainWindow)
        self.actionProject.setObjectName(u"actionProject")
        self.actionEditor = QAction(MainWindow)
        self.actionEditor.setObjectName(u"actionEditor")
        self.actionOpenFile = QAction(MainWindow)
        self.actionOpenFile.setObjectName(u"actionOpenFile")
        self.actionOpenProject = QAction(MainWindow)
        self.actionOpenProject.setObjectName(u"actionOpenProject")
        self.actionRecentProject = QAction(MainWindow)
        self.actionRecentProject.setObjectName(u"actionRecentProject")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1920, 22))
        self.menuProject = QMenu(self.menubar)
        self.menuProject.setObjectName(u"menuProject")
        self.menuWindow = QMenu(self.menubar)
        self.menuWindow.setObjectName(u"menuWindow")
        self.menuSettings = QMenu(self.menubar)
        self.menuSettings.setObjectName(u"menuSettings")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.menubar.addAction(self.menuProject.menuAction())
        self.menubar.addAction(self.menuWindow.menuAction())
        self.menubar.addAction(self.menuSettings.menuAction())
        self.menuProject.addAction(self.actionOpenFile)
        self.menuProject.addAction(self.actionOpenProject)
        self.menuProject.addAction(self.actionRecentProject)
        self.menuWindow.addAction(self.actionAI_Asister)
        self.menuSettings.addAction(self.actionProject)
        self.menuSettings.addAction(self.actionEditor)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"AI Tools", None))
        self.actionAI_Asister.setText(QCoreApplication.translate("MainWindow", u"AI\u52a9\u624b", None))
        self.actionEditorSettings.setText(QCoreApplication.translate("MainWindow", u"\u7f16\u8f91\u5668\u8bbe\u7f6e", None))
        self.actionProjectSettings.setText(QCoreApplication.translate("MainWindow", u"\u9879\u76ee\u8bbe\u7f6e", None))
        self.actionProject.setText(QCoreApplication.translate("MainWindow", u"\u9879\u76ee\u8bbe\u7f6e", None))
        self.actionEditor.setText(QCoreApplication.translate("MainWindow", u"\u7f16\u8f91\u5668\u8bbe\u7f6e", None))
        self.actionOpenFile.setText(QCoreApplication.translate("MainWindow", u"\u6253\u5f00\u6587\u4ef6", None))
        self.actionOpenProject.setText(QCoreApplication.translate("MainWindow", u"\u6253\u5f00\u9879\u76ee", None))
        self.actionRecentProject.setText(QCoreApplication.translate("MainWindow", u"\u6253\u5f00\u6700\u8fd1\u7684\u9879\u76ee", None))
        self.menuProject.setTitle(QCoreApplication.translate("MainWindow", u"\u9879\u76ee", None))
        self.menuWindow.setTitle(QCoreApplication.translate("MainWindow", u"\u7a97\u53e3", None))
        self.menuSettings.setTitle(QCoreApplication.translate("MainWindow", u"\u8bbe\u7f6e", None))
    # retranslateUi

