from functools import wraps
import traceback
from typing import Callable, Any
from utils.logger import GameLogger

logger = GameLogger(__name__)


def exception_handler(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 记录详细错误信息和堆栈跟踪
            logger.error(f"错误：{str(e)}\n"
                         f"模块：{func.__module__}\n"
                         f"函数：{func.__name__}\n"
                         f"位置：{func.__code__.co_filename}:{func.__code__.co_firstlineno}\n"
                         f"堆栈信息:\n{traceback.format_exc()}")  # 同时启用exc_info记录堆栈
            return None
    return wrapper


def exception_handler(recovery_func: Callable = None, max_retries: int = 3):
    """
    全局异常处理装饰器
    Args:
        recovery_func: 异常恢复函数
        max_retries: 最大重试次数
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            retries = 0
            last_exception = None

            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logger.error(
                        f"函数 {func.__name__} 执行失败: {str(e)},traceback:{traceback.format_exc()},args:{args},kwargs:{kwargs}",
                    )

                    if recovery_func:
                        recovery_result = recovery_func()
                        if not recovery_result:
                            break

                    retries += 1

            # 达到最大重试次数后执行恢复逻辑
            if recovery_func:
                return recovery_func()
            raise last_exception if last_exception else RuntimeError("未知错误")

        return wrapper

    return decorator


def error_notify(level: str = "ERROR"):
    """
    异常通知装饰器（示例）
    Args:
        level: 日志级别
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.log(
                    level,
                    f"[{func.__name__}] 严重错误: {str(e)}",
                    extra={"exception": e}
                )
                raise

        return wrapper

    return decorator
