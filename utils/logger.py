import logging
import sys
from typing import Optional
from utils.event_bus import EventBus, LOG_UPDATE

class ColorFormatter(logging.Formatter):
    """彩色日志格式化器"""
    COLORS = {
        'DEBUG': '\033[36m',  # 青色
        'INFO': '\033[32m',   # 绿色
        'WARNING': '\033[33m', # 黄色
        'ERROR': '\033[31m',  # 红色
        'CRITICAL': '\033[41m', # 红底
        'RESET': '\033[0m'    # 重置
    }

    def format(self, record):
        level_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        message = super().format(record)
        return f"{level_color}{message}{self.COLORS['RESET']}"


class UILogHandler(logging.Handler):
    """UI日志处理器，将日志发送到UI界面"""
    def __init__(self, module_name: str):
        super().__init__()
        self.module_name = module_name
        self.event_bus = EventBus()
        
    def emit(self, record):
        """
        发送日志记录到UI
        :param record: 日志记录
        """
        try:
            message = self.format(record)
            # 触发日志更新事件，将模块名和消息发送到UI
            self.event_bus.trigger(LOG_UPDATE, self.module_name, message)
        except Exception:
            self.handleError(record)

    def format(self, record):
        message = f"[{record.levelname}] {record.getMessage()}"
        return f"{message}"

class GameLogger:
    """游戏日志工具类"""
    def __init__(self, module_name: str, log_file: Optional[str] = None):
        """
        初始化日志记录器
        :param module_name: 模块名称
        :param log_file: 日志文件路径(可选)
        """
        self.module_name = module_name
        self.logger = logging.getLogger(module_name)
        self.logger.setLevel(logging.DEBUG)
        
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = ColorFormatter(
            f'%(asctime)s - %(levelname)s - {module_name} - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # UI日志处理器
        ui_handler = UILogHandler(module_name)
        ui_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        ui_handler.setFormatter(ui_formatter)
        self.logger.addHandler(ui_handler)
        
        # 文件处理器(如果指定了日志文件)
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_formatter = logging.Formatter(
                f'%(asctime)s - %(levelname)s - {module_name} - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
    
    def debug(self, msg: str):
        self.logger.debug(msg)
    
    def info(self, msg: str):
        self.logger.info(msg)
    
    def warning(self, msg: str):
        self.logger.warning(msg)
    
    def error(self, msg: str):
        self.logger.error(msg)
    
    def critical(self, msg: str):
        self.logger.critical(msg)

# 示例用法
if __name__ == "__main__":
    logger = GameLogger("TEST")
    logger.debug("调试信息")
    logger.info("普通信息")
    logger.warning("警告信息")
    logger.error("错误信息")
    logger.critical("严重错误")