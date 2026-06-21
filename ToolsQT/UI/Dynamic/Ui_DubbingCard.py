# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'Ui_DubbingCard.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout,
    QLabel, QPushButton, QSizePolicy, QSpacerItem,
    QVBoxLayout, QWidget)

class Ui_DubbingCard(object):
    def setupUi(self, DubbingCard):
        if not DubbingCard.objectName():
            DubbingCard.setObjectName(u"DubbingCard")
        DubbingCard.resize(480, 72)
        self.cardLayout = QVBoxLayout(DubbingCard)
        self.cardLayout.setSpacing(4)
        self.cardLayout.setObjectName(u"cardLayout")
        self.cardLayout.setContentsMargins(10, 6, 10, 6)
        self.header = QHBoxLayout()
        self.header.setSpacing(6)
        self.header.setObjectName(u"header")
        self.idLabel = QLabel(DubbingCard)
        self.idLabel.setObjectName(u"idLabel")
        self.idLabel.setMinimumSize(QSize(50, 0))

        self.header.addWidget(self.idLabel)

        self.charCombo = QComboBox(DubbingCard)
        self.charCombo.setObjectName(u"charCombo")
        self.charCombo.setMinimumSize(QSize(80, 0))

        self.header.addWidget(self.charCombo)

        self.emoLabel = QLabel(DubbingCard)
        self.emoLabel.setObjectName(u"emoLabel")

        self.header.addWidget(self.emoLabel)

        self.headerSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.header.addItem(self.headerSpacer)

        self.emoBtn = QPushButton(DubbingCard)
        self.emoBtn.setObjectName(u"emoBtn")
        self.emoBtn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.header.addWidget(self.emoBtn)

        self.audioLabel = QLabel(DubbingCard)
        self.audioLabel.setObjectName(u"audioLabel")
        self.audioLabel.setMinimumSize(QSize(120, 0))
        self.audioLabel.setMaximumSize(QSize(120, 16777215))

        self.header.addWidget(self.audioLabel)


        self.cardLayout.addLayout(self.header)

        self.textLabel = QLabel(DubbingCard)
        self.textLabel.setObjectName(u"textLabel")
        self.textLabel.setWordWrap(True)

        self.cardLayout.addWidget(self.textLabel)

        self.timeLabel = QLabel(DubbingCard)
        self.timeLabel.setObjectName(u"timeLabel")

        self.cardLayout.addWidget(self.timeLabel)


        self.retranslateUi(DubbingCard)

        QMetaObject.connectSlotsByName(DubbingCard)
    # setupUi

    def retranslateUi(self, DubbingCard):
        self.idLabel.setText(QCoreApplication.translate("DubbingCard", u"#0", None))
        self.idLabel.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 11px; color: #888; font-weight: bold;", None))
        self.charCombo.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 12px; font-weight: bold; color: #333;", None))
        self.emoLabel.setText("")
        self.emoLabel.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 11px; color: #e67e22; background: #fdf2e9; padding: 1px 6px; border-radius: 3px;", None))
        self.emoBtn.setText(QCoreApplication.translate("DubbingCard", u"\U0001f3ad", None))
#if QT_CONFIG(tooltip)
        self.emoBtn.setToolTip(QCoreApplication.translate("DubbingCard", u"\u8bbe\u7f6e\u60c5\u7eea\u53c2\u8003\u97f3\u9891", None))
#endif // QT_CONFIG(tooltip)
        self.emoBtn.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 11px; padding: 0; background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 3px;", None))
        self.audioLabel.setText(QCoreApplication.translate("DubbingCard", u"\u23f3 \u672a\u751f\u6210", None))
        self.audioLabel.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 10px; color: #999; padding: 0 4px;", None))
        self.textLabel.setText("")
        self.textLabel.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 15px; color: #222; padding: 2px 0;", None))
        self.timeLabel.setText("")
        self.timeLabel.setStyleSheet(QCoreApplication.translate("DubbingCard", u"font-size: 10px; color: #bbb; padding: 0;", None))
        pass
    # retranslateUi

