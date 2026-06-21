# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_MediaView.ui'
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
    QSizePolicy, QSlider, QVBoxLayout, QWidget)
class Ui_MediaViewer(object):
    def setupUi(self, MediaViewer):
        if not MediaViewer.objectName():
            MediaViewer.setObjectName(u"MediaViewer")
        self.mediaLayout = QVBoxLayout(MediaViewer)
        self.mediaLayout.setSpacing(0)
        self.mediaLayout.setObjectName(u"mediaLayout")
        self.mediaLayout.setContentsMargins(0, 0, 0, 0)
        self.videoContainer = QWidget(MediaViewer)
        self.videoContainer.setObjectName(u"videoContainer")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(1)
        sizePolicy.setVerticalStretch(1)
        sizePolicy.setHeightForWidth(self.videoContainer.sizePolicy().hasHeightForWidth())
        self.videoContainer.setSizePolicy(sizePolicy)

        self.mediaLayout.addWidget(self.videoContainer)

        self.mediaLabel = QLabel(MediaViewer)
        self.mediaLabel.setObjectName(u"mediaLabel")
        self.mediaLabel.setAlignment(Qt.AlignCenter)

        self.mediaLayout.addWidget(self.mediaLabel)

        self.controlBar = QHBoxLayout()
        self.controlBar.setSpacing(6)
        self.controlBar.setObjectName(u"controlBar")
        self.btnPlay = QPushButton(MediaViewer)
        self.btnPlay.setObjectName(u"btnPlay")
        self.btnPlay.setFixedWidth(40)

        self.controlBar.addWidget(self.btnPlay)

        self.positionSlider = QSlider(MediaViewer)
        self.positionSlider.setObjectName(u"positionSlider")
        self.positionSlider.setOrientation(Qt.Horizontal)

        self.controlBar.addWidget(self.positionSlider)

        self.timeLabel = QLabel(MediaViewer)
        self.timeLabel.setObjectName(u"timeLabel")

        self.controlBar.addWidget(self.timeLabel)

        self.btnSystemPlayer = QPushButton(MediaViewer)
        self.btnSystemPlayer.setObjectName(u"btnSystemPlayer")
        self.btnSystemPlayer.setFixedWidth(90)

        self.controlBar.addWidget(self.btnSystemPlayer)


        self.mediaLayout.addLayout(self.controlBar)


        self.retranslateUi(MediaViewer)

        QMetaObject.connectSlotsByName(MediaViewer)
    # setupUi

    def retranslateUi(self, MediaViewer):
        self.videoContainer.setStyleSheet(QCoreApplication.translate("MediaViewer", u"background: black;", None))
        self.mediaLabel.setText("")
        self.mediaLabel.setStyleSheet(QCoreApplication.translate("MediaViewer", u"color: #aaa; font-size: 14px; padding: 8px;", None))
        self.btnPlay.setText(QCoreApplication.translate("MediaViewer", u"\u25b6", None))
        self.timeLabel.setText(QCoreApplication.translate("MediaViewer", u"00:00 / 00:00", None))
        self.timeLabel.setStyleSheet(QCoreApplication.translate("MediaViewer", u"color: #aaa; font-size: 12px;", None))
        self.btnSystemPlayer.setText(QCoreApplication.translate("MediaViewer", u"\u5916\u90e8\u64ad\u653e\u5668", None))
#if QT_CONFIG(tooltip)
        self.btnSystemPlayer.setToolTip(QCoreApplication.translate("MediaViewer", u"\u7528\u7cfb\u7edf\u9ed8\u8ba4\u64ad\u653e\u5668\u6253\u5f00", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

