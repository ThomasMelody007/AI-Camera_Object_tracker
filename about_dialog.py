"""Application identity and technology details for the About window."""
import platform
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QGridLayout, QApplication,
)

VERSION = "1.0.1"
REPOSITORY = "https://github.com/ThomasMelody007/AI-Camera_Object_tracker"
CHANGELOG = REPOSITORY + "/blob/main/CHANGELOG.md"


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About ARGUS Vision")
        self.setObjectName("aboutDialog")
        self.setMinimumSize(430, 550)
        self.resize(510, 705)
        self.setStyleSheet("""
            QDialog#aboutDialog, QScrollArea, QWidget#aboutContents {
                background: #090c12; color: #e5ebf5;
            }
            /* Override the parent application's QWidget background on every label. */
            QLabel { color: #e5ebf5; background: transparent; border: none; }
            QLabel#creditHeading { background: transparent; color: #c5ccd6;
                font-size: 14px; font-weight: 700; }
            QLabel#eyebrow { color: #9ca3af; font-size: 10px; font-weight: 700; }
            QLabel#product { color: #f0f1f3; font-size: 29px; font-weight: 700; }
            QLabel#muted { color: #a1aab4; }
            QLabel#version { background: #202631; border-radius: 10px;
                padding: 5px 14px; color: #d0d5db; }
            QLabel#heading { color: #d7dce2; font-size: 12px; font-weight: 700; }
            QLabel#field { color: #8994a3; }
            QLabel#creditSubtitle { color: #a1aab4; font-size: 13px; }
            QLabel#founderName { color: #f0f1f3; font-size: 16px; font-weight: 700; }
            QLabel#founderIcon { background: #202b38; border-radius: 14px; }
            QFrame#rule { background: #29313b; max-height: 1px; }
            QPushButton { background: #233247; border: 1px solid #34445b;
                border-radius: 7px; padding: 8px 14px; color: #e5ebf5; }
            QPushButton:hover { background: #30435d; }
            QPushButton#link { background: transparent; border: 0;
                color: #9ee1d1; padding: 5px 0; text-align: right; }
            QPushButton#link:hover { color: #c5f8ed; text-decoration: underline; }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        body = QWidget()
        body.setObjectName("aboutContents")
        content = QVBoxLayout(body)
        content.setContentsMargins(30, 25, 30, 15)
        content.setSpacing(12)
        scroll.setWidget(body)

        eyebrow = self.label("ABOUT / APPLICATION INFORMATION", "eyebrow")
        content.addWidget(eyebrow)
        brand = QVBoxLayout()
        brand.setSpacing(5)
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_file = Path(__file__).resolve().parent / "assets" / "argus_logo.png"
        if getattr(sys, "frozen", False):
            logo_file = Path(sys._MEIPASS) / "assets" / "argus_logo.png"
        if logo_file.is_file():
            pix = QPixmap(str(logo_file))
            if not pix.isNull():
                logo.setPixmap(pix.scaled(160, 95, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
        brand.addWidget(logo)
        product = self.label("ARGUS Vision", "product")
        product.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.addWidget(product)
        tagline = self.label("Intelligence through observation.", "muted")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.addWidget(tagline)
        version_row = QHBoxLayout()
        version_row.addStretch()
        version_row.addWidget(self.label(f"Version {VERSION}", "version"))
        version_row.addStretch()
        brand.addLayout(version_row)
        content.addLayout(brand)

        self.rule(content)
        content.addWidget(self.label("DEVELOPED BY", "creditHeading"))
        company = self.label("ARGUS Intelligence")
        company.setStyleSheet("font-size: 19px; font-weight: 700;")
        content.addWidget(company)
        content.addWidget(self.label("Computer Vision & Intelligent Systems", "creditSubtitle"))

        self.rule(content)
        content.addWidget(self.label("FOUNDER & DEVELOPER", "creditHeading"))
        founder_row = QHBoxLayout()
        founder_row.setSpacing(15)
        person_icon = self.label("", "founderIcon")
        person_icon.setFixedSize(60, 60)
        art = QPixmap(60, 60)
        art.fill(Qt.GlobalColor.transparent)
        painter = QPainter(art)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#cbd5e1"), 2, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawEllipse(25, 17, 10, 10)
        painter.drawArc(21, 30, 18, 16, 0, 180 * 16)
        painter.end()
        person_icon.setPixmap(art)
        person_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        founder_row.addWidget(person_icon)
        founder_text = QVBoxLayout()
        founder_text.setSpacing(5)
        founder_text.addWidget(self.label("Thomas Melody", "founderName"))
        founder_text.addWidget(self.label("Founder & Lead Developer", "creditSubtitle"))
        founder_row.addLayout(founder_text)
        founder_row.addStretch()
        content.addLayout(founder_row)

        self.rule(content)
        content.addWidget(self.label("APPLICATION", "heading"))
        details = QGridLayout()
        details.setHorizontalSpacing(20)
        details.setVerticalSpacing(10)
        for r, (key, value) in enumerate((
            ("Developer", "ARGUS Intelligence"),
            ("Platform", "Windows Desktop"),
            ("Object detection", "YOLO26n"),
            ("Object tracking", "ByteTrack"),
            ("Face detection", "YuNet"),
        )):
            details.addWidget(self.label(key, "field"), r, 0)
            value_label = self.label(value)
            value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            details.addWidget(value_label, r, 1)
        details.setColumnStretch(0, 1)
        content.addLayout(details)

        self.rule(content)
        content.addWidget(self.label("DEVELOPMENT", "heading"))
        links = QGridLayout()
        links.addWidget(self.label("Repository", "field"), 0, 0)
        links.addWidget(self.link("GitHub / ARGUS Vision", REPOSITORY), 0, 1)
        links.addWidget(self.label("Changelog", "field"), 1, 0)
        links.addWidget(self.link("View release history", CHANGELOG), 1, 1)
        links.setColumnStretch(0, 1)
        content.addLayout(links)

        self.rule(content)
        copyright_label = self.label("© 2026 ARGUS Intelligence. All rights reserved.", "muted")
        copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        copyright_label.setWordWrap(True)
        content.addWidget(copyright_label)
        content.addStretch()

        close_row = QHBoxLayout()
        close_row.addStretch()
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        close_row.addWidget(close)
        outer.addLayout(close_row)
        outer.setContentsMargins(0, 0, 14, 12)

    @staticmethod
    def label(text, object_name=None):
        item = QLabel(text)
        if object_name:
            item.setObjectName(object_name)
        return item

    @staticmethod
    def rule(layout):
        frame = QFrame()
        frame.setObjectName("rule")
        frame.setFixedHeight(1)
        layout.addWidget(frame)

    @staticmethod
    def link(label, url):
        button = QPushButton(label)
        button.setObjectName("link")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
        return button
