# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'EmotionEditor.ui'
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
from PySide6.QtWidgets import (QApplication, QDialog, QGridLayout, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)
class Ui_EmotionEditor(object):
    def setupUi(self, EmotionEditor):
        if not EmotionEditor.objectName():
            EmotionEditor.setObjectName(u"EmotionEditor")
        EmotionEditor.resize(400, 340)
        self.rootLayout = QVBoxLayout(EmotionEditor)
        self.rootLayout.setSpacing(4)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(10, 8, 10, 8)
        self.presetLayout = QHBoxLayout()
        self.presetLayout.setSpacing(4)
        self.presetLayout.setObjectName(u"presetLayout")

        self.rootLayout.addLayout(self.presetLayout)

        self.sliderGrid = QGridLayout()
        self.sliderGrid.setObjectName(u"sliderGrid")
        self.sliderGrid.setHorizontalSpacing(6)
        self.sliderGrid.setVerticalSpacing(2)

        self.rootLayout.addLayout(self.sliderGrid)

        self.bottomLayout = QHBoxLayout()
        self.bottomLayout.setSpacing(8)
        self.bottomLayout.setObjectName(u"bottomLayout")
        self.sumLabel = QLabel(EmotionEditor)
        self.sumLabel.setObjectName(u"sumLabel")

        self.bottomLayout.addWidget(self.sumLabel)

        self.bottomSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.bottomLayout.addItem(self.bottomSpacer)

        self.okBtn = QPushButton(EmotionEditor)
        self.okBtn.setObjectName(u"okBtn")

        self.bottomLayout.addWidget(self.okBtn)

        self.resetBtn = QPushButton(EmotionEditor)
        self.resetBtn.setObjectName(u"resetBtn")

        self.bottomLayout.addWidget(self.resetBtn)

        self.cancelBtn = QPushButton(EmotionEditor)
        self.cancelBtn.setObjectName(u"cancelBtn")

        self.bottomLayout.addWidget(self.cancelBtn)


        self.rootLayout.addLayout(self.bottomLayout)


        self.retranslateUi(EmotionEditor)

        QMetaObject.connectSlotsByName(EmotionEditor)
    # setupUi

    def retranslateUi(self, EmotionEditor):
        EmotionEditor.setWindowTitle(QCoreApplication.translate("EmotionEditor", u"\u7f16\u8f91\u60c5\u7eea\u5411\u91cf", None))
        EmotionEditor.setStyleSheet(QCoreApplication.translate("EmotionEditor", u"\n"
"   QDialog { background: #fff8e1; }\n"
"  ", None))
        self.sumLabel.setText(QCoreApplication.translate("EmotionEditor", u"\u03a3 = 1.00", None))
        self.sumLabel.setStyleSheet(QCoreApplication.translate("EmotionEditor", u"font-size: 14px; font-weight: bold; color: #4caf50;", None))
        self.okBtn.setText(QCoreApplication.translate("EmotionEditor", u"\u786e\u8ba4", None))
        self.resetBtn.setText(QCoreApplication.translate("EmotionEditor", u"\u91cd\u7f6e", None))
        self.cancelBtn.setText(QCoreApplication.translate("EmotionEditor", u"\u53d6\u6d88", None))
    # retranslateUi

