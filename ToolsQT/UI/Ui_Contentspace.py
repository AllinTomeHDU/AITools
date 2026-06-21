# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_Contentspace.ui'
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
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QSlider, QSpacerItem, QStackedWidget,
    QTextEdit, QVBoxLayout, QWidget)

class Ui_Contentspace(object):
    def setupUi(self, Contentspace):
        if not Contentspace.objectName():
            Contentspace.setObjectName(u"Contentspace")
        Contentspace.resize(800, 600)
        self.rootLayout = QVBoxLayout(Contentspace)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(0, 0, 0, 0)
        self.textToolbar = QWidget(Contentspace)
        self.textToolbar.setObjectName(u"textToolbar")
        self.textToolbar.setVisible(False)
        self.toolbarLayout = QHBoxLayout(self.textToolbar)
        self.toolbarLayout.setObjectName(u"toolbarLayout")
        self.toolbarLayout.setContentsMargins(8, 4, 8, 4)
        self.btnAnalyzeText = QPushButton(self.textToolbar)
        self.btnAnalyzeText.setObjectName(u"btnAnalyzeText")

        self.toolbarLayout.addWidget(self.btnAnalyzeText)

        self.btnOptimizeText = QPushButton(self.textToolbar)
        self.btnOptimizeText.setObjectName(u"btnOptimizeText")

        self.toolbarLayout.addWidget(self.btnOptimizeText)

        self.toolbarSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.toolbarLayout.addItem(self.toolbarSpacer)


        self.rootLayout.addWidget(self.textToolbar)

        self.contentStack = QStackedWidget(Contentspace)
        self.contentStack.setObjectName(u"contentStack")
        self.textEditor = QTextEdit()
        self.textEditor.setObjectName(u"textEditor")
        self.contentStack.addWidget(self.textEditor)
        self.codeViewer = QTextEdit()
        self.codeViewer.setObjectName(u"codeViewer")
        self.codeViewer.setReadOnly(True)
        self.contentStack.addWidget(self.codeViewer)
        self.mediaPage = QWidget()
        self.mediaPage.setObjectName(u"mediaPage")
        self.mediaLayout = QVBoxLayout(self.mediaPage)
        self.mediaLayout.setObjectName(u"mediaLayout")
        self.mediaLayout.setContentsMargins(0, 0, 0, 0)
        self.videoContainer = QWidget(self.mediaPage)
        self.videoContainer.setObjectName(u"videoContainer")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(1)
        sizePolicy.setHeightForWidth(self.videoContainer.sizePolicy().hasHeightForWidth())
        self.videoContainer.setSizePolicy(sizePolicy)

        self.mediaLayout.addWidget(self.videoContainer)

        self.mediaLabel = QLabel(self.mediaPage)
        self.mediaLabel.setObjectName(u"mediaLabel")
        self.mediaLabel.setAlignment(Qt.AlignCenter)

        self.mediaLayout.addWidget(self.mediaLabel)

        self.controlBar = QHBoxLayout()
        self.controlBar.setObjectName(u"controlBar")
        self.btnPlay = QPushButton(self.mediaPage)
        self.btnPlay.setObjectName(u"btnPlay")
        self.btnPlay.setFixedWidth(40)

        self.controlBar.addWidget(self.btnPlay)

        self.positionSlider = QSlider(self.mediaPage)
        self.positionSlider.setObjectName(u"positionSlider")
        self.positionSlider.setOrientation(Qt.Horizontal)

        self.controlBar.addWidget(self.positionSlider)

        self.timeLabel = QLabel(self.mediaPage)
        self.timeLabel.setObjectName(u"timeLabel")

        self.controlBar.addWidget(self.timeLabel)

        self.btnSystemPlayer = QPushButton(self.mediaPage)
        self.btnSystemPlayer.setObjectName(u"btnSystemPlayer")
        self.btnSystemPlayer.setFixedWidth(90)

        self.controlBar.addWidget(self.btnSystemPlayer)


        self.mediaLayout.addLayout(self.controlBar)

        self.contentStack.addWidget(self.mediaPage)

        self.rootLayout.addWidget(self.contentStack)


        self.retranslateUi(Contentspace)

        QMetaObject.connectSlotsByName(Contentspace)
    # setupUi

    def retranslateUi(self, Contentspace):
        self.btnAnalyzeText.setText(QCoreApplication.translate("Contentspace", u"\U0001f4dd \U00006587\U0000672c\U00005206\U00006790", None))
#if QT_CONFIG(tooltip)
        self.btnAnalyzeText.setToolTip(QCoreApplication.translate("Contentspace", u"\u5206\u6790\u89d2\u8272\u4fe1\u606f\u5e76\u914d\u7f6e\u89d2\u8272\u53c2\u8003\u97f3\u9891", None))
#endif // QT_CONFIG(tooltip)
        self.btnAnalyzeText.setStyleSheet(QCoreApplication.translate("Contentspace", u"font-size: 12px; padding: 4px 10px;", None))
        self.btnOptimizeText.setText(QCoreApplication.translate("Contentspace", u"\u2728 \u6587\u672c\u4f18\u5316", None))
#if QT_CONFIG(tooltip)
        self.btnOptimizeText.setToolTip(QCoreApplication.translate("Contentspace", u"\u751f\u6210\u6709\u58f0\u4e66\u5bf9\u767d\u811a\u672c\u6587\u4ef6", None))
#endif // QT_CONFIG(tooltip)
        self.btnOptimizeText.setStyleSheet(QCoreApplication.translate("Contentspace", u"font-size: 12px; padding: 4px 10px;", None))
        self.textEditor.setPlaceholderText(QCoreApplication.translate("Contentspace", u"\u6253\u5f00\u4e00\u4e2a\u6587\u6863\u4ee5\u5f00\u59cb\u7f16\u8f91\u2026", None))
        self.textEditor.setStyleSheet(QCoreApplication.translate("Contentspace", u"QTextEdit { font-size: 14px; } QScrollBar:vertical { width: 14px; } QScrollBar::handle:vertical { min-height: 40px; background: #c0c0c0; border-radius: 5px; border: 2px solid transparent; } QScrollBar::handle:vertical:hover { background: #a0a0a0; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }", None))
        self.codeViewer.setPlaceholderText(QCoreApplication.translate("Contentspace", u"\u9009\u62e9\u4ee3\u7801\u6587\u4ef6\u4ee5\u67e5\u770b\u5185\u5bb9\u2026", None))
        self.codeViewer.setStyleSheet(QCoreApplication.translate("Contentspace", u"QTextEdit { font-size: 14px; } QScrollBar:vertical { width: 14px; } QScrollBar::handle:vertical { min-height: 40px; background: #c0c0c0; border-radius: 5px; border: 2px solid transparent; } QScrollBar::handle:vertical:hover { background: #a0a0a0; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }", None))
        self.videoContainer.setStyleSheet(QCoreApplication.translate("Contentspace", u"background: black;", None))
        self.mediaLabel.setText("")
        self.mediaLabel.setStyleSheet(QCoreApplication.translate("Contentspace", u"color: #aaa; font-size: 14px; padding: 8px;", None))
        self.btnPlay.setText(QCoreApplication.translate("Contentspace", u"\u25b6", None))
        self.timeLabel.setText(QCoreApplication.translate("Contentspace", u"00:00 / 00:00", None))
        self.timeLabel.setStyleSheet(QCoreApplication.translate("Contentspace", u"color: #aaa; font-size: 12px;", None))
        self.btnSystemPlayer.setText(QCoreApplication.translate("Contentspace", u"\u5916\u90e8\u64ad\u653e\u5668", None))
#if QT_CONFIG(tooltip)
        self.btnSystemPlayer.setToolTip(QCoreApplication.translate("Contentspace", u"\u7528\u7cfb\u7edf\u9ed8\u8ba4\u64ad\u653e\u5668\u6253\u5f00", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

