"""
微信小程序跳转工具 - 主程序
支持生成 URL Scheme、URL Link、小程序码
"""
import sys
import os
import io
import qrcode
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QTextEdit, QTabWidget,
    QGroupBox, QFormLayout, QSpinBox, QCheckBox, QFileDialog, QMessageBox,
    QFrame, QSplitter
)
from PyQt5.QtGui import QPixmap, QImage, QFont, QClipboard
from PyQt5.QtCore import Qt, QByteArray, QBuffer

from wechat_api import WeChatMiniProgramAPI
from config import WECHAT_CONFIG


class MiniProgramTool(QMainWindow):
    """微信小程序跳转工具主窗口"""
    
    def __init__(self):
        super().__init__()
        self.api = None
        self.current_qr_image = None
        self.init_ui()
    
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle("微信小程序跳转工具")
        self.setMinimumSize(800, 700)
        
        # 主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 配置区域
        config_group = self.create_config_group()
        main_layout.addWidget(config_group)
        
        # 标签页
        tab_widget = QTabWidget()
        tab_widget.addTab(self.create_scheme_tab(), "URL Scheme")
        tab_widget.addTab(self.create_urllink_tab(), "URL Link (H5)")
        tab_widget.addTab(self.create_qrcode_tab(), "小程序码/二维码")
        tab_widget.addTab(self.create_local_qr_tab(), "本地生成二维码")
        main_layout.addWidget(tab_widget)
        
        # 加载配置
        self.load_config()
    
    def create_config_group(self) -> QGroupBox:
        """创建配置区域"""
        group = QGroupBox("小程序配置")
        layout = QFormLayout()
        
        self.app_id_input = QLineEdit()
        self.app_id_input.setPlaceholderText("请输入小程序 AppID")
        layout.addRow("AppID:", self.app_id_input)
        
        self.app_secret_input = QLineEdit()
        self.app_secret_input.setPlaceholderText("请输入小程序 AppSecret")
        self.app_secret_input.setEchoMode(QLineEdit.Password)
        layout.addRow("AppSecret:", self.app_secret_input)
        
        # 连接按钮
        btn_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接验证")
        self.connect_btn.clicked.connect(self.connect_api)
        btn_layout.addWidget(self.connect_btn)
        
        self.status_label = QLabel("未连接")
        self.status_label.setStyleSheet("color: gray;")
        btn_layout.addWidget(self.status_label)
        btn_layout.addStretch()
        
        layout.addRow("", btn_layout)
        group.setLayout(layout)
        return group

    def create_scheme_tab(self) -> QWidget:
        """创建 URL Scheme 标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 输入区域
        input_group = QGroupBox("参数设置")
        form_layout = QFormLayout()
        
        self.scheme_path = QLineEdit()
        self.scheme_path.setPlaceholderText("例如: pages/index/index")
        form_layout.addRow("页面路径:", self.scheme_path)
        
        self.scheme_query = QLineEdit()
        self.scheme_query.setPlaceholderText("例如: id=123&name=test")
        form_layout.addRow("页面参数:", self.scheme_query)
        
        self.scheme_env = QComboBox()
        self.scheme_env.addItems(["release (正式版)", "trial (体验版)", "develop (开发版)"])
        form_layout.addRow("版本类型:", self.scheme_env)
        
        self.scheme_expire_days = QSpinBox()
        self.scheme_expire_days.setRange(1, 30)
        self.scheme_expire_days.setValue(30)
        form_layout.addRow("有效天数:", self.scheme_expire_days)
        
        input_group.setLayout(form_layout)
        layout.addWidget(input_group)
        
        # 生成按钮
        self.scheme_btn = QPushButton("生成 URL Scheme")
        self.scheme_btn.clicked.connect(self.generate_scheme)
        self.scheme_btn.setMinimumHeight(40)
        layout.addWidget(self.scheme_btn)
        
        # 结果区域
        result_group = QGroupBox("生成结果")
        result_layout = QVBoxLayout()
        
        self.scheme_result = QTextEdit()
        self.scheme_result.setReadOnly(True)
        self.scheme_result.setMaximumHeight(100)
        result_layout.addWidget(self.scheme_result)
        
        btn_layout = QHBoxLayout()
        copy_btn = QPushButton("复制链接")
        copy_btn.clicked.connect(lambda: self.copy_to_clipboard(self.scheme_result.toPlainText()))
        btn_layout.addWidget(copy_btn)
        
        qr_btn = QPushButton("生成二维码")
        qr_btn.clicked.connect(lambda: self.generate_local_qr(self.scheme_result.toPlainText()))
        btn_layout.addWidget(qr_btn)
        btn_layout.addStretch()
        
        result_layout.addLayout(btn_layout)
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
        
        layout.addStretch()
        return widget
    
    def create_urllink_tab(self) -> QWidget:
        """创建 URL Link 标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 输入区域
        input_group = QGroupBox("参数设置")
        form_layout = QFormLayout()
        
        self.urllink_path = QLineEdit()
        self.urllink_path.setPlaceholderText("例如: pages/index/index")
        form_layout.addRow("页面路径:", self.urllink_path)
        
        self.urllink_query = QLineEdit()
        self.urllink_query.setPlaceholderText("例如: id=123&name=test")
        form_layout.addRow("页面参数:", self.urllink_query)
        
        self.urllink_env = QComboBox()
        self.urllink_env.addItems(["release (正式版)", "trial (体验版)", "develop (开发版)"])
        form_layout.addRow("版本类型:", self.urllink_env)
        
        self.urllink_expire_days = QSpinBox()
        self.urllink_expire_days.setRange(1, 30)
        self.urllink_expire_days.setValue(30)
        form_layout.addRow("有效天数:", self.urllink_expire_days)
        
        input_group.setLayout(form_layout)
        layout.addWidget(input_group)
        
        # 生成按钮
        self.urllink_btn = QPushButton("生成 URL Link (H5链接)")
        self.urllink_btn.clicked.connect(self.generate_urllink)
        self.urllink_btn.setMinimumHeight(40)
        layout.addWidget(self.urllink_btn)
        
        # 结果区域
        result_group = QGroupBox("生成结果")
        result_layout = QVBoxLayout()
        
        self.urllink_result = QTextEdit()
        self.urllink_result.setReadOnly(True)
        self.urllink_result.setMaximumHeight(100)
        result_layout.addWidget(self.urllink_result)
        
        btn_layout = QHBoxLayout()
        copy_btn = QPushButton("复制链接")
        copy_btn.clicked.connect(lambda: self.copy_to_clipboard(self.urllink_result.toPlainText()))
        btn_layout.addWidget(copy_btn)
        
        qr_btn = QPushButton("生成二维码")
        qr_btn.clicked.connect(lambda: self.generate_local_qr(self.urllink_result.toPlainText()))
        btn_layout.addWidget(qr_btn)
        btn_layout.addStretch()
        
        result_layout.addLayout(btn_layout)
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
        
        layout.addStretch()
        return widget

    def create_qrcode_tab(self) -> QWidget:
        """创建小程序码标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 输入区域
        input_group = QGroupBox("参数设置")
        form_layout = QFormLayout()
        
        self.qrcode_path = QLineEdit()
        self.qrcode_path.setPlaceholderText("例如: pages/index/index?id=123")
        form_layout.addRow("页面路径:", self.qrcode_path)
        
        self.qrcode_width = QSpinBox()
        self.qrcode_width.setRange(280, 1280)
        self.qrcode_width.setValue(430)
        form_layout.addRow("图片宽度:", self.qrcode_width)
        
        self.qrcode_env = QComboBox()
        self.qrcode_env.addItems(["release (正式版)", "trial (体验版)", "develop (开发版)"])
        form_layout.addRow("版本类型:", self.qrcode_env)
        
        self.qrcode_hyaline = QCheckBox("透明背景")
        form_layout.addRow("", self.qrcode_hyaline)
        
        input_group.setLayout(form_layout)
        layout.addWidget(input_group)
        
        # 生成按钮
        btn_layout = QHBoxLayout()
        self.qrcode_btn = QPushButton("生成小程序码 (无限制)")
        self.qrcode_btn.clicked.connect(self.generate_wxacode)
        self.qrcode_btn.setMinimumHeight(40)
        btn_layout.addWidget(self.qrcode_btn)
        
        self.simple_qr_btn = QPushButton("生成二维码 (有限制)")
        self.simple_qr_btn.clicked.connect(self.generate_simple_qr)
        self.simple_qr_btn.setMinimumHeight(40)
        btn_layout.addWidget(self.simple_qr_btn)
        
        layout.addLayout(btn_layout)
        
        # 结果区域
        result_group = QGroupBox("生成结果")
        result_layout = QVBoxLayout()
        
        self.qrcode_label = QLabel("小程序码将显示在这里")
        self.qrcode_label.setAlignment(Qt.AlignCenter)
        self.qrcode_label.setMinimumSize(300, 300)
        self.qrcode_label.setStyleSheet("border: 1px solid #ccc; background: white;")
        result_layout.addWidget(self.qrcode_label)
        
        save_btn = QPushButton("保存图片")
        save_btn.clicked.connect(self.save_qrcode)
        result_layout.addWidget(save_btn)
        
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
        
        return widget
    
    def create_local_qr_tab(self) -> QWidget:
        """创建本地二维码生成标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 说明
        info_label = QLabel(
            "本地生成二维码：无需调用微信API，直接将任意链接转为二维码。\n"
            "适用于已有 URL Scheme 或 URL Link 的情况。"
        )
        info_label.setStyleSheet("color: #666; padding: 10px;")
        layout.addWidget(info_label)
        
        # 输入区域
        input_group = QGroupBox("输入链接")
        form_layout = QFormLayout()
        
        self.local_qr_input = QTextEdit()
        self.local_qr_input.setPlaceholderText(
            "输入要转换的链接，例如:\n"
            "weixin://dl/business/?t=xxx\n"
            "https://wxaurl.cn/xxx"
        )
        self.local_qr_input.setMaximumHeight(100)
        form_layout.addRow("链接:", self.local_qr_input)
        
        self.local_qr_size = QSpinBox()
        self.local_qr_size.setRange(100, 1000)
        self.local_qr_size.setValue(300)
        form_layout.addRow("二维码大小:", self.local_qr_size)
        
        input_group.setLayout(form_layout)
        layout.addWidget(input_group)
        
        # 生成按钮
        self.local_qr_btn = QPushButton("生成二维码")
        self.local_qr_btn.clicked.connect(self.generate_local_qr_from_input)
        self.local_qr_btn.setMinimumHeight(40)
        layout.addWidget(self.local_qr_btn)
        
        # 结果区域
        result_group = QGroupBox("生成结果")
        result_layout = QVBoxLayout()
        
        self.local_qr_label = QLabel("二维码将显示在这里")
        self.local_qr_label.setAlignment(Qt.AlignCenter)
        self.local_qr_label.setMinimumSize(300, 300)
        self.local_qr_label.setStyleSheet("border: 1px solid #ccc; background: white;")
        result_layout.addWidget(self.local_qr_label)
        
        save_btn = QPushButton("保存图片")
        save_btn.clicked.connect(self.save_local_qrcode)
        result_layout.addWidget(save_btn)
        
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
        
        return widget

    def load_config(self):
        """加载配置"""
        if WECHAT_CONFIG.get("app_id"):
            self.app_id_input.setText(WECHAT_CONFIG["app_id"])
        if WECHAT_CONFIG.get("app_secret"):
            self.app_secret_input.setText(WECHAT_CONFIG["app_secret"])
    
    def connect_api(self):
        """连接微信API"""
        app_id = self.app_id_input.text().strip()
        app_secret = self.app_secret_input.text().strip()
        
        if not app_id or not app_secret:
            QMessageBox.warning(self, "警告", "请输入 AppID 和 AppSecret")
            return
        
        try:
            self.api = WeChatMiniProgramAPI(app_id, app_secret)
            self.api.get_access_token()
            self.status_label.setText("已连接 ✓")
            self.status_label.setStyleSheet("color: green;")
            QMessageBox.information(self, "成功", "连接成功！")
        except Exception as e:
            self.status_label.setText("连接失败")
            self.status_label.setStyleSheet("color: red;")
            QMessageBox.critical(self, "错误", f"连接失败: {str(e)}")
    
    def get_env_version(self, combo: QComboBox) -> str:
        """获取版本类型"""
        text = combo.currentText()
        if "release" in text:
            return "release"
        elif "trial" in text:
            return "trial"
        else:
            return "develop"
    
    def generate_scheme(self):
        """生成 URL Scheme"""
        if not self.api:
            QMessageBox.warning(self, "警告", "请先连接微信API")
            return
        
        try:
            result = self.api.generate_url_scheme(
                path=self.scheme_path.text().strip(),
                query=self.scheme_query.text().strip(),
                env_version=self.get_env_version(self.scheme_env),
                expire_type=2,
                expire_interval=self.scheme_expire_days.value()
            )
            
            if result["success"]:
                self.scheme_result.setText(result["openlink"])
            else:
                self.scheme_result.setText(f"错误: {result['error']}")
        except Exception as e:
            self.scheme_result.setText(f"错误: {str(e)}")
    
    def generate_urllink(self):
        """生成 URL Link"""
        if not self.api:
            QMessageBox.warning(self, "警告", "请先连接微信API")
            return
        
        try:
            result = self.api.generate_url_link(
                path=self.urllink_path.text().strip(),
                query=self.urllink_query.text().strip(),
                env_version=self.get_env_version(self.urllink_env),
                expire_type=2,
                expire_interval=self.urllink_expire_days.value()
            )
            
            if result["success"]:
                self.urllink_result.setText(result["url_link"])
            else:
                self.urllink_result.setText(f"错误: {result['error']}")
        except Exception as e:
            self.urllink_result.setText(f"错误: {str(e)}")
    
    def generate_wxacode(self):
        """生成小程序码"""
        if not self.api:
            QMessageBox.warning(self, "警告", "请先连接微信API")
            return
        
        try:
            result = self.api.generate_qrcode(
                path=self.qrcode_path.text().strip(),
                width=self.qrcode_width.value(),
                is_hyaline=self.qrcode_hyaline.isChecked(),
                env_version=self.get_env_version(self.qrcode_env)
            )
            
            if result["success"]:
                self.display_qrcode(result["image_data"], self.qrcode_label)
                self.current_qr_image = result["image_data"]
            else:
                QMessageBox.critical(self, "错误", f"生成失败: {result['error']}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成失败: {str(e)}")
    
    def generate_simple_qr(self):
        """生成普通二维码"""
        if not self.api:
            QMessageBox.warning(self, "警告", "请先连接微信API")
            return
        
        try:
            result = self.api.generate_simple_qrcode(
                path=self.qrcode_path.text().strip(),
                width=self.qrcode_width.value()
            )
            
            if result["success"]:
                self.display_qrcode(result["image_data"], self.qrcode_label)
                self.current_qr_image = result["image_data"]
            else:
                QMessageBox.critical(self, "错误", f"生成失败: {result['error']}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成失败: {str(e)}")

    def display_qrcode(self, image_data: bytes, label: QLabel):
        """显示二维码图片"""
        pixmap = QPixmap()
        pixmap.loadFromData(image_data)
        scaled = pixmap.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        label.setPixmap(scaled)
    
    def save_qrcode(self):
        """保存小程序码"""
        if not self.current_qr_image:
            QMessageBox.warning(self, "警告", "没有可保存的图片")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "保存图片", "miniprogram_qrcode.png", "PNG图片 (*.png)"
        )
        if filename:
            with open(filename, "wb") as f:
                f.write(self.current_qr_image)
            QMessageBox.information(self, "成功", "图片已保存")
    
    def generate_local_qr(self, content: str):
        """根据内容生成本地二维码"""
        if not content.strip():
            QMessageBox.warning(self, "警告", "没有可生成二维码的内容")
            return
        
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(content.strip())
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # 转换为 bytes
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            image_data = buffer.getvalue()
            
            # 显示
            pixmap = QPixmap()
            pixmap.loadFromData(image_data)
            scaled = pixmap.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            # 弹出显示
            msg = QMessageBox(self)
            msg.setWindowTitle("二维码")
            msg.setIconPixmap(scaled)
            msg.setText("扫描二维码跳转小程序")
            msg.exec_()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成二维码失败: {str(e)}")
    
    def generate_local_qr_from_input(self):
        """从输入框生成本地二维码"""
        content = self.local_qr_input.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "警告", "请输入链接内容")
            return
        
        try:
            size = self.local_qr_size.value()
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(content)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # 转换为 bytes
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            self.local_qr_image = buffer.getvalue()
            
            # 显示
            self.display_qrcode(self.local_qr_image, self.local_qr_label)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成二维码失败: {str(e)}")
    
    def save_local_qrcode(self):
        """保存本地生成的二维码"""
        if not hasattr(self, 'local_qr_image') or not self.local_qr_image:
            QMessageBox.warning(self, "警告", "没有可保存的图片")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "保存图片", "qrcode.png", "PNG图片 (*.png)"
        )
        if filename:
            with open(filename, "wb") as f:
                f.write(self.local_qr_image)
            QMessageBox.information(self, "成功", "图片已保存")
    
    def copy_to_clipboard(self, text: str):
        """复制到剪贴板"""
        if text.strip():
            clipboard = QApplication.clipboard()
            clipboard.setText(text.strip())
            QMessageBox.information(self, "成功", "已复制到剪贴板")
        else:
            QMessageBox.warning(self, "警告", "没有可复制的内容")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 设置字体
    font = QFont("Microsoft YaHei", 9)
    app.setFont(font)
    
    window = MiniProgramTool()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
