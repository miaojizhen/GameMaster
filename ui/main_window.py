from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QDialog, \
    QTextEdit,  QGridLayout, QFrame, QSplitter
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap, QTextCursor
import re
from ui.view_model import ViewModel
from utils.logger import GameLogger


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.screen_container = None
        self.screen_grid = None
        self.editor_widget = None
        self.logger = GameLogger("main window")
        self.view_model = ViewModel()
        self.refresh_btn = None
        self.device_list_layout = None
        self.device_list = None
        self.screen_display = None
        self.edit_btn = None
        self.setWindowTitle("龙之谷训练系统")
        self.resize(980, 800)
        self.setup_ui()
        # 连接ViewModel信号
        self.view_model.working_state_changed.connect(self._on_working_state_changed)
        self.view_model.frame_updated.connect(self.update_screen_display)
        self.view_model.log_updated.connect(self.update_global_log_display)
        self.view_model.device_list_changed.connect(self._on_devices_updated)
        # 初始化设备列表
        self.update_device_display()

    def setup_ui(self):
        """设置主界面"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 创建主布局（垂直分割）
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # 创建顶部工具栏
        toolbar = QHBoxLayout()
        self.refresh_btn = self.create_button("刷新设备", "#2196F3", "#0b7dda", self.update_device_display)
        toolbar.addWidget(self.refresh_btn)
        toolbar.addStretch()

        main_layout.addLayout(toolbar)

        # 创建中间主要内容区域（水平分割）
        content_splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧设备列表区域
        device_panel = QFrame()
        device_panel.setFrameStyle(QFrame.Shape.StyledPanel)
        device_layout = QVBoxLayout(device_panel)
        device_layout.setContentsMargins(5, 5, 5, 5)

        # 设备列表标题
        device_title = QLabel("设备列表")
        device_title.setStyleSheet("font-size: 16px; font-weight: bold; padding: 5px;")
        device_layout.addWidget(device_title)

        # 滚动区域用于设备列表
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.device_list = QWidget()
        self.device_list_layout = QVBoxLayout(self.device_list)
        self.device_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.device_list_layout.setSpacing(5)
        scroll.setWidget(self.device_list)
        device_layout.addWidget(scroll)

        # 右侧显示区域
        display_panel = QFrame()
        display_panel.setFrameStyle(QFrame.Shape.StyledPanel)
        display_layout = QVBoxLayout(display_panel)
        display_layout.setContentsMargins(5, 5, 5, 5)

        # 投屏显示区域
        screen_title = QLabel("设备投屏")
        screen_title.setStyleSheet("font-size: 16px; font-weight: bold; padding: 5px;")
        display_layout.addWidget(screen_title)

        # 投屏容器
        self.screen_container = QScrollArea()
        self.screen_container.setWidgetResizable(True)
        self.screen_grid = QWidget()
        self.screen_grid.setLayout(QGridLayout())
        self.screen_container.setWidget(self.screen_grid)
        display_layout.addWidget(self.screen_container, 3)

        # 日志显示区域
        log_title = QLabel("运行日志")
        log_title.setStyleSheet("font-size: 16px; font-weight: bold; padding: 5px;")
        display_layout.addWidget(log_title)

        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        display_layout.addWidget(self.log_display, 1)

        # 添加到分割器
        content_splitter.addWidget(device_panel)
        content_splitter.addWidget(display_panel)
        content_splitter.setSizes([300, 680])  # 设置初始大小

        main_layout.addWidget(content_splitter)

    def create_button(self, text, color, hover_color, on_click):
        btn = QPushButton(text)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
        """)
        btn.clicked.connect(on_click)
        return btn

    def update_device_display(self):
        """
        更新设备列表显示
        """
        # 清空现有设备列表
        for i in reversed(range(self.device_list_layout.count())):
            widget = self.device_list_layout.takeAt(i).widget()
            if widget:
                widget.deleteLater()
        self.view_model.refresh_devices()

    def _on_devices_updated(self, devices):
        """处理设备列表更新"""
        # 清空现有设备列表
        for i in reversed(range(self.device_list_layout.count())):
            widget = self.device_list_layout.takeAt(i).widget()
            if widget:
                widget.deleteLater()

        # 为每个设备创建控件
        for device in devices:
            device_widget = self._create_device_widget(device)
            self.device_list_layout.addWidget(device_widget)

        # 如果没有设备，显示提示信息
        if not devices:
            no_device_label = QLabel("未找到连接的设备")
            no_device_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_device_label.setStyleSheet("color: #999; font-size: 14px;")
            self.device_list_layout.addWidget(no_device_label)

    def _create_device_widget(self, device):
        """创建单个设备控件"""
        device_id = device['id']
        device_name = device['name']

        # 设备容器
        container = QFrame()
        container.setFrameStyle(QFrame.Shape.StyledPanel)
        container.setProperty("device_id", device_id)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 设备信息
        info_layout = QHBoxLayout()
        device_label = QLabel(f"{device_name}\n{device_id}")
        device_label.setStyleSheet("font-weight: bold;")
        info_layout.addWidget(device_label)
        info_layout.addStretch()
        layout.addLayout(info_layout)

        # 控制按钮布局
        buttons_layout = QGridLayout()
        buttons_layout.setSpacing(5)

        # 录制按钮
        work_btn = self.create_device_button(
            "启动", "#4CAF50", "#45a049",
            lambda _, did=device_id: self._toggle_working(did),
            "work_btn", device_id
        )
        buttons_layout.addWidget(work_btn, 0, 0)
        
        # 截图按钮
        screenshot_btn = self.create_device_button(
            "截图", "#FF9800", "#F57C00",
            lambda _, did=device_id: self._take_screenshot(did),
            "screenshot_btn", device_id
        )
        buttons_layout.addWidget(screenshot_btn, 0, 1)
        
        # 标注按钮
        label_btn = self.create_device_button(
            "标注", "#9C27B0", "#7B1FA2",
            lambda _, did=device_id: self._auto_label(did),
            "label_btn", device_id
        )
        buttons_layout.addWidget(label_btn, 1, 0, 1, 2)  # 跨两列
        
        layout.addLayout(buttons_layout)
        return container

    def create_device_button(self, text, color, hover_color, on_click, object_name, device_id):
        """
        创建设备相关的按钮
        :param text: 按钮文本
        :param color: 按钮颜色
        :param hover_color: 按钮悬停颜色
        :param on_click: 按钮点击事件
        :param object_name: 按钮对象名称
        :param device_id: 设备ID
        :return: 创建的按钮对象
        """
        btn = self.create_button(text, color, hover_color, on_click)
        btn.setObjectName(object_name)
        btn.setProperty("device_id", device_id)
        btn.setProperty("is_active", False)
        return btn

    def update_button_state(self, btn, is_active, active_text, active_color, active_hover_color, inactive_text,
                            inactive_color, inactive_hover_color):
        btn.setText(active_text if is_active else inactive_text)
        btn.setProperty("is_active", is_active)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {active_color if is_active else inactive_color};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {active_hover_color if is_active else inactive_hover_color};
            }}
        """)

    def _toggle_working(self, device_id):
        """切换录制状态"""
        sender = self.sender()
        is_active = sender.property("is_active")
        if is_active:
            self.view_model.stop_work(device_id)
        else:
            self.view_model.start_work(device_id)
            
    def _take_screenshot(self, device_id):
        """截图并保存"""
        try:
            success = self.view_model.take_screenshot(device_id)
            if success:
                self.logger.info(f"设备 {device_id} 截图成功")
            else:
                self.logger.warning(f"设备 {device_id} 截图失败")
        except Exception as e:
            self.logger.error(f"截图失败: {str(e)}")

    def _auto_label(self, device_id):
        """自动标注截图"""
        try:
            success = self.view_model.auto_label(device_id)
            if success:
                self.logger.info(f"设备 {device_id} 自动标注完成")
            else:
                self.logger.warning(f"设备 {device_id} 自动标注失败")
        except Exception as e:
            self.logger.error(f"自动标注失败: {str(e)}")

    def _on_working_state_changed(self, device_id, is_working):
        """
        处理设备状态变化
        :param device_id: 设备ID
        :param is_working: 是否正在工作
        """
        self.logger.info(f"设备 {device_id} 状态变化: {'工作中' if is_working else '已停止'}")
        for i in range(self.device_list_layout.count()):
            widget = self.device_list_layout.itemAt(i).widget()
            if widget and widget.property("device_id") == device_id:
                record_btn = widget.findChild(QPushButton, "work_btn")
                if record_btn:
                    self.update_button_state(
                        record_btn, is_working, "停止", "#f44336", "#d32f2f", "启动", "#4CAF50", "#45a049"
                    )

    def update_screen_display(self, device_id, frame):
        """更新屏幕显示"""
        try:
            # 查找或创建设备显示控件
            display_widget = None
            for i in range(self.screen_grid.layout().count()):
                widget = self.screen_grid.layout().itemAt(i).widget()
                if widget and widget.property("device_id") == device_id:
                    display_widget = widget
                    break

            # 如果没有找到，创建新的显示控件
            if not display_widget:
                display_widget = self._create_screen_display_widget(device_id)
                row = self.screen_grid.layout().count() // 2
                col = self.screen_grid.layout().count() % 2
                self.screen_grid.layout().addWidget(display_widget, row, col)

            # 更新显示
            display_label = display_widget.findChild(QLabel, "screen_display")
            if display_label and frame is not None:
                # 将numpy数组转换为QImage
                height, width, channel = frame.shape
                bytes_per_line = 3 * width
                frame_rgb = frame[:, :, ::-1]  # BGR转RGB
                qimage = QImage(frame_rgb.data.tobytes(), width, height, bytes_per_line, QImage.Format.Format_RGB888)

                # 转换为QPixmap并缩放
                pixmap = QPixmap.fromImage(qimage)
                item_width = display_widget.width() or 300
                pixmap = pixmap.scaledToWidth(item_width - 20, Qt.TransformationMode.SmoothTransformation)

                display_label.setPixmap(pixmap)

        except Exception as e:
            self.logger.error(f"更新屏幕显示失败: {str(e)}")

    def _create_screen_display_widget(self, device_id):
        """创建屏幕显示控件"""
        widget = QFrame()
        widget.setFrameStyle(QFrame.Shape.StyledPanel)
        widget.setProperty("device_id", device_id)
        layout = QVBoxLayout(widget)

        # 设备标题
        title = QLabel(f"设备: {device_id}")
        title.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(title)

        # 屏幕显示区域
        screen_display = QLabel()
        screen_display.setObjectName("screen_display")
        screen_display.setMinimumSize(240, 135)
        screen_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        screen_display.setText("等待画面...")
        layout.addWidget(screen_display)

        return widget

    def update_global_log_display(self, module_name, message):
        """更新全局日志显示"""
        # 提取日志级别
        level_match = re.search(r'\[(INFO|WARNING|ERROR|DEBUG|CRITICAL)]', message)
        level = level_match.group(1) if level_match else 'INFO'
        
        # 定义级别颜色映射
        level_colors = {
            'INFO': '#4CAF50',      # 绿色
            'WARNING': '#FFC107',   # 黄色
            'ERROR': '#F44336',     # 红色
            'DEBUG': '#2196F3',     # 蓝色
            'CRITICAL': '#9C27B0'   # 紫色
        }
        
        # 获取对应颜色，默认黑色
        color = level_colors.get(level, '#000000')
        log_entry = f"[{module_name}] {message}"
        
        # 使用HTML格式添加带颜色的日志
        self.log_display.moveCursor(QTextCursor.MoveOperation.End)
        self.log_display.insertHtml(f'<span style="color: {color};">{log_entry}</span><br>')
        # 自动滚动到底部
        self.log_display.verticalScrollBar().setValue(self.log_display.verticalScrollBar().maximum())