import sys
import warnings

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    # 创建应用
    app = QApplication(sys.argv)
    # 屏蔽特定警告
    warnings.filterwarnings(
        "ignore",
        message=".*'pin_memory' argument is set as true but not supported on MPS now.*",
        category=UserWarning
    )
    # 创建并显示主窗口
    window = MainWindow()
    window.show()

    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
