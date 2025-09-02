
import subprocess
import numpy as np
import cv2
from typing import Optional,  Dict, Any

from numpy import ndarray

class ScreenCapture:
    """
    屏幕截图和视频采集模块
    """
    def __init__(self, device_id: str):
        self.device_id = device_id

    def get_screenshot(self) -> ndarray | None | Any:
        """
        使用adb命令获取屏幕截图并转换为numpy数组格式
        自动处理竖屏旋转为横屏
        :return: numpy数组格式的图像数据
        """
        try:
            # 执行adb截图命令
            cmd = f'adb -s {self.device_id} exec-out screencap -p'
            process = subprocess.Popen(
                cmd.split(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0
            )
            screenshot_data, _ = process.communicate()
            # 转换为numpy数组
            nparr = np.frombuffer(screenshot_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("无法解码图像数据")

            # 自动旋转竖屏为横屏
            h, w = img.shape[:2]
            if w < h:
                img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

            return img
        except Exception as e:
            print(f"设备 {self.device_id} 截图失败: {str(e)}")
            return None
