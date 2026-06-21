# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'EmotionPresetEditor.ui'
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
    QPushButton, QScrollArea, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)

class Ui_EmotionPresetEditor(object):
    def setupUi(self, EmotionPresetEditor):
        if not EmotionPresetEditor.objectName():
            EmotionPresetEditor.setObjectName(u"EmotionPresetEditor")
        EmotionPresetEditor.resize(675, 361)
        EmotionPresetEditor.setMaximumSize(QSize(16777215, 380))
        self.cardLayout = QVBoxLayout(EmotionPresetEditor)
        self.cardLayout.setSpacing(8)
        self.cardLayout.setObjectName(u"cardLayout")
        self.cardLayout.setContentsMargins(16, 16, 16, 16)
        self.titleRow = QHBoxLayout()
        self.titleRow.setObjectName(u"titleRow")
        self.cardTitle = QLabel(EmotionPresetEditor)
        self.cardTitle.setObjectName(u"cardTitle")
        font = QFont()
        font.setPointSize(15)
        font.setBold(True)
        self.cardTitle.setFont(font)

        self.titleRow.addWidget(self.cardTitle)

        self.cardHint = QLabel(EmotionPresetEditor)
        self.cardHint.setObjectName(u"cardHint")

        self.titleRow.addWidget(self.cardHint)

        self.titleSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.titleRow.addItem(self.titleSpacer)

        self.saveBtn = QPushButton(EmotionPresetEditor)
        self.saveBtn.setObjectName(u"saveBtn")

        self.titleRow.addWidget(self.saveBtn)

        self.restoreBtn = QPushButton(EmotionPresetEditor)
        self.restoreBtn.setObjectName(u"restoreBtn")

        self.titleRow.addWidget(self.restoreBtn)

        self.addPresetBtn = QPushButton(EmotionPresetEditor)
        self.addPresetBtn.setObjectName(u"addPresetBtn")

        self.titleRow.addWidget(self.addPresetBtn)


        self.cardLayout.addLayout(self.titleRow)

        self.presetScroll = QScrollArea(EmotionPresetEditor)
        self.presetScroll.setObjectName(u"presetScroll")
        self.presetScroll.setWidgetResizable(True)
        self.presetContainer = QWidget()
        self.presetContainer.setObjectName(u"presetContainer")
        self.presetContainer.setGeometry(QRect(0, 0, 641, 291))
        self.presetLayout = QVBoxLayout(self.presetContainer)
        self.presetLayout.setSpacing(0)
        self.presetLayout.setObjectName(u"presetLayout")
        self.presetLayout.setContentsMargins(0, 0, 0, 0)
        self.presetScroll.setWidget(self.presetContainer)

        self.cardLayout.addWidget(self.presetScroll)


        self.retranslateUi(EmotionPresetEditor)

        QMetaObject.connectSlotsByName(EmotionPresetEditor)
    # setupUi

    def retranslateUi(self, EmotionPresetEditor):
        EmotionPresetEditor.setStyleSheet(QCoreApplication.translate("EmotionPresetEditor", u"QFrame#EmotionPresetEditor { background: #fff8f0; border: 1px solid #f0c78e; border-radius: 8px; }\n"
"QLabel#cardTitle { color: #e67e22; }\n"
"QLabel#cardHint { color: #b08060; font-size: 12px; }", None))
        self.cardTitle.setText(QCoreApplication.translate("EmotionPresetEditor", u"情绪预设编辑器", None))
        self.cardHint.setStyleSheet("")
        self.cardHint.setText(QCoreApplication.translate("EmotionPresetEditor", u"各维度和≈1.0，平静≥0.5，其他≤0.5", None))
        self.saveBtn.setText(QCoreApplication.translate("EmotionPresetEditor", u"保存", None))
        self.restoreBtn.setText(QCoreApplication.translate("EmotionPresetEditor", u"重置", None))
        self.addPresetBtn.setText(QCoreApplication.translate("EmotionPresetEditor", u"添加", None))
        self.presetScroll.setStyleSheet("")
    # retranslateUi
