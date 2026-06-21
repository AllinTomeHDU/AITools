# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_CharacterCard.ui'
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
    QPushButton, QSizePolicy, QVBoxLayout, QWidget)

class Ui_CharacterDubbingCard(object):
    def setupUi(self, CharacterDubbingCard):
        if not CharacterDubbingCard.objectName():
            CharacterDubbingCard.setObjectName(u"CharacterDubbingCard")
        CharacterDubbingCard.resize(360, 52)
        CharacterDubbingCard.setMinimumSize(QSize(0, 52))
        CharacterDubbingCard.setMaximumSize(QSize(16777215, 52))
        self.cardLayout = QVBoxLayout(CharacterDubbingCard)
        self.cardLayout.setSpacing(2)
        self.cardLayout.setObjectName(u"cardLayout")
        self.cardLayout.setContentsMargins(6, 3, 6, 3)
        self.line1 = QHBoxLayout()
        self.line1.setSpacing(0)
        self.line1.setObjectName(u"line1")
        self.charInfoLabel = QLabel(CharacterDubbingCard)
        self.charInfoLabel.setObjectName(u"charInfoLabel")
        self.charInfoLabel.setTextFormat(Qt.RichText)

        self.line1.addWidget(self.charInfoLabel)


        self.cardLayout.addLayout(self.line1)

        self.line2 = QHBoxLayout()
        self.line2.setSpacing(4)
        self.line2.setObjectName(u"line2")
        self.audioStatusLabel = QLabel(CharacterDubbingCard)
        self.audioStatusLabel.setObjectName(u"audioStatusLabel")

        self.line2.addWidget(self.audioStatusLabel)

        self.previewBtn = QPushButton(CharacterDubbingCard)
        self.previewBtn.setObjectName(u"previewBtn")
        self.previewBtn.setMinimumSize(QSize(26, 20))
        self.previewBtn.setMaximumSize(QSize(26, 20))
        self.previewBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.line2.addWidget(self.previewBtn)

        self.pickAudioBtn = QPushButton(CharacterDubbingCard)
        self.pickAudioBtn.setObjectName(u"pickAudioBtn")
        self.pickAudioBtn.setMinimumSize(QSize(90, 20))
        self.pickAudioBtn.setMaximumSize(QSize(90, 20))
        self.pickAudioBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.line2.addWidget(self.pickAudioBtn)

        self.aiDubbingBtn = QPushButton(CharacterDubbingCard)
        self.aiDubbingBtn.setObjectName(u"aiDubbingBtn")
        self.aiDubbingBtn.setMinimumSize(QSize(48, 20))
        self.aiDubbingBtn.setMaximumSize(QSize(48, 20))
        self.aiDubbingBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.line2.addWidget(self.aiDubbingBtn)


        self.cardLayout.addLayout(self.line2)


        self.retranslateUi(CharacterDubbingCard)

        QMetaObject.connectSlotsByName(CharacterDubbingCard)
    # setupUi

    def retranslateUi(self, CharacterDubbingCard):
        self.charInfoLabel.setText(QCoreApplication.translate("CharacterDubbingCard", u"\u89d2\u8272\u540d\uff1a\u63cf\u8ff0", None))
        self.charInfoLabel.setStyleSheet(QCoreApplication.translate("CharacterDubbingCard", u"font-size: 14px; color: #444;", None))
        self.audioStatusLabel.setText(QCoreApplication.translate("CharacterDubbingCard", u"\u672a\u9009\u97f3\u9891", None))
        self.audioStatusLabel.setStyleSheet(QCoreApplication.translate("CharacterDubbingCard", u"color: #888; font-size: 12px;", None))
        self.previewBtn.setText(QCoreApplication.translate("CharacterDubbingCard", u"\u25b6", None))
#if QT_CONFIG(tooltip)
        self.previewBtn.setToolTip(QCoreApplication.translate("CharacterDubbingCard", u"\u8bd5\u542c\u53c2\u8003\u97f3\u9891", None))
#endif // QT_CONFIG(tooltip)
        self.pickAudioBtn.setText(QCoreApplication.translate("CharacterDubbingCard", u"\u9009\u62e9\u53c2\u8003\u97f3\u9891", None))
#if QT_CONFIG(tooltip)
        self.pickAudioBtn.setToolTip(QCoreApplication.translate("CharacterDubbingCard", u"\u9009\u62e9\u53c2\u8003\u97f3\u9891\u6587\u4ef6", None))
#endif // QT_CONFIG(tooltip)
        self.aiDubbingBtn.setText(QCoreApplication.translate("CharacterDubbingCard", u"AI\u914d\u97f3", None))
#if QT_CONFIG(tooltip)
        self.aiDubbingBtn.setToolTip(QCoreApplication.translate("CharacterDubbingCard", u"AI \u6839\u636e\u97f3\u8272\u63a8\u8350\u81ea\u52a8\u9009\u62e9\u914d\u97f3\u6587\u4ef6", None))
#endif // QT_CONFIG(tooltip)
        pass
    # retranslateUi

