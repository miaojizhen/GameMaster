import time
import random
import subprocess
from typing import Tuple, List, Dict

from cfg import ADBConfig
from utils.logger import GameLogger


class ADBController:
    _device_cache = {}
    _logger = GameLogger("ADBController")
    _recording_processes = {}
    MAX_SWIPE_DISTANCE = 600  # 类级别常量
    START_X = 280
    START_Y = 800
    DISTANCE = 85

    _operation_history = {}  # 操作历史记录
    _sensitivity_settings = {
        'view': 0.8,  # 视角灵敏度
        'move': 1.2  # 移动灵敏度
    }

    @staticmethod
    def get_connected_devices() -> List[Dict[str, str]]:
        """
        获取已连接的ADB设备列表
        返回:
            List[Dict[str, str]]: 设备列表，每个设备包含name和id字段
        """
        try:
            output = subprocess.check_output(['adb', 'devices'], stderr=subprocess.STDOUT).decode()
            devices = []
            for line in output.splitlines()[1:]:  # 跳过第一行标题
                if line.strip() and 'device' in line:
                    device_id = line.split('\t')[0]
                    # 获取设备名称
                    model_output = subprocess.check_output(
                        ['adb', '-s', device_id, 'shell', 'getprop', 'ro.product.model'],
                        stderr=subprocess.STDOUT
                    ).decode().strip()
                    devices.append({
                        'id': device_id,
                        'name': model_output or f"设备 {len(devices) + 1}"
                    })
            return devices
        except subprocess.CalledProcessError as e:
            print(f'获取设备列表失败: {e}')
            return []
        except Exception as e:
            print(f'未知错误: {e}')
            return []

    @staticmethod
    def get_screen_resolution(device_serial: str) -> Tuple[int, int]:
        """
        静态方法获取屏幕分辨率
        """
        if device_serial in ADBController._device_cache:
            return ADBController._device_cache[device_serial]

        try:
            cmd = f'adb -s {device_serial} shell wm size'
            output = subprocess.check_output(cmd.split(), stderr=subprocess.STDOUT).decode()
            resolution = output.strip().split('Physical size: ')[-1].split('x')
            width, height = int(resolution[0]), int(resolution[1])
            # 如果宽度小于高度，交换宽高值
            if width < height:
                width, height = height, width
            ADBController._device_cache[device_serial] = (width, height)
            return ADBController._device_cache[device_serial]
        except Exception as e:
            print(f'获取分辨率失败: {e}')
            return 1920, 1080

    @staticmethod
    def run_subprocess(device_serial: str, cmd: str) -> None:
        """
        静态方法运行命令
        """
        try:
            if 'touch' in cmd or 'swipe' in cmd:
                # 验证设备序列号格式
                if not device_serial or ':' not in device_serial:
                    raise ValueError(f"Invalid device serial: {device_serial}")

                # 提取坐标参数
                coords = [p for p in cmd.split() if p.replace('.', '').isdigit()]
                if len(coords) < 2:
                    raise ValueError(f"Invalid coordinates in command: {cmd}")

                # 验证坐标范围
                width, height = ADBController.get_screen_resolution(device_serial)
                for coord in coords[:4]:  # 只验证前4个坐标(x1,y1,x2,y2)
                    if not 0 <= float(coord) <= max(width, height):
                        raise ValueError(f"Coordinate {coord} out of screen range")

                # 验证持续时间参数
                if 'swipe' in cmd and len(coords) >= 5:
                    duration = float(coords[4])
                    if duration < 100 or duration > 5000:
                        raise ValueError(f"Invalid duration {duration}ms, must be between 100-5000ms")
                # 执行命令
                subprocess.run(cmd, shell=True, check=True)
        except subprocess.CalledProcessError as e:
            ADBController._logger.error(f'ADB命令执行失败: {e}')
            # 尝试重新连接设备
            ADBController._device_cache.pop(device_serial, None)
            raise
        except (ValueError, IndexError) as e:
            ADBController._logger.error(f'参数验证失败: {e}')
            raise

    @staticmethod
    def joystick_control(device_serial: str, dx:float, dy:float, duration: float = 300):
        """
        摇杆控制。

        参数:
            direction (Tuple[float, float]): 方向向量 (x, y) 范围(-1.0~1.0)
            duration (float): 操作持续时间（毫秒）
        """
        # 固定滑动距离
        fixed_distance = 200

        # 归一化方向向量
        norm = (dx ** 2 + dy ** 2) ** 0.5
        if norm == 0:
            norm = 1  # 避免除以零
        normalized_direction = (dx / norm, dy / norm)

        # 计算目标点坐标并添加随机偏移
        start_x, start_y = ADBController.START_X, ADBController.START_Y
        end_x = start_x + int(normalized_direction[0] * fixed_distance) + random.randint(-10, 10)
        end_y = start_y + int(normalized_direction[1] * fixed_distance) + random.randint(-10, 10)

        # 动态调整滑动持续时间，增加随机性
        adjusted_duration = int(duration) + random.randint(-50, 50)
        adjusted_duration = max(100, min(adjusted_duration, 5000))  # 确保持续时间在有效范围内

        # 执行滑动操作
        ADBController.run_subprocess(device_serial,
                                     f'adb -s {device_serial} shell input touchscreen swipe {start_x} {start_y} {end_x} {end_y} {adjusted_duration}')
        # 添加日志记录
        ADBController._logger.info(f"移动摇杆: direction=({dx},{dy}), duration={duration}ms")

    @staticmethod
    def click(device_serial: str, bbox: Tuple[int, int, int, int] = None, duration: int = 50):
        """
        带随机延时的点击方法。
        参数:
            x (int): 点击坐标X
            y (int): 点击坐标Y
            duration (int): 点击持续时间(毫秒)
            bbox (Tuple[int, int, int, int]): 可选，边界框坐标(left, top, right, bottom)
        """
        # 如果提供了bbox，计算中心点
        if bbox is not None:
            left, top, right, bottom = bbox
            x = (left + right) // 2
            y = (top + bottom) // 2
            # 添加随机偏移模拟人类操作
            x += random.randint(-5, 5)
            y += random.randint(-5, 5)
            # 添加随机延时
            time.sleep(random.uniform(0.1, 0.3))

        # 动态调整滑动持续时间，增加随机性
        adjusted_duration = int(duration) + random.randint(-50, 50)
        adjusted_duration = max(100, min(adjusted_duration, 5000))  # 确保持续时间在有效范围内

        # 执行点击
        subprocess.run(f'adb -s {device_serial} shell input touchscreen swipe {x} {y} {x} {y} {adjusted_duration}', shell=True,
                       check=True)
        time.sleep(duration / 1000)
        # 不需要单独执行up操作，swipe命令已经包含完整的触摸操作

    @staticmethod
    def click_offset(device_serial: str, bbox: Tuple[int, int, int, int], x_offset: int, y_offset: int,
                     duration: int = 50):
        """
        带偏移量的点击方法，点击位置在bbox外的指定偏移位置。
        参数:
            device_serial (str): 设备序列号
            bbox (Tuple[int, int, int, int]): 边界框坐标(left, top, right, bottom)
            x_offset (int): X轴偏移量
            y_offset (int): Y轴偏移量
            duration (int): 点击持续时间(毫秒)
        """
        left, top, right, bottom = bbox
        # 根据x_offset正负决定点击位置
        if x_offset < 0:
            x = left - abs(x_offset)  # 左侧偏移
        else:
            x = right + x_offset  # 右侧偏移

        # 根据y_offset正负决定点击位置
        if y_offset < 0:
            y = top - abs(y_offset)  # 上方偏移
        else:
            y = bottom + y_offset  # 下方偏移

        # 添加随机偏移模拟人类操作
        x += random.randint(-5, 5)
        y += random.randint(-5, 5)

        # 动态调整滑动持续时间，增加随机性
        adjusted_duration = int(duration) + random.randint(-50, 50)
        adjusted_duration = max(100, min(adjusted_duration, 5000))  # 确保持续时间在有效范围内

        # 执行点击
        subprocess.run(f'adb -s {device_serial} shell input touchscreen swipe {x} {y} {x} {y} {adjusted_duration}', shell=True,
                       check=True)
        time.sleep(duration / 1000)
        # 不需要单独执行up操作，swipe命令已经包含完整的触摸操作

    @staticmethod
    def start_dragon_nest(device_id: str):
        """启动龙之谷游戏"""
        package_name = ADBConfig.game_package
        activity_name = ADBConfig.game_activity
        try:
            subprocess.run(f'adb -s {device_id} shell am start -n {package_name}/{activity_name}',
                           shell=True, check=True)
            print("龙之谷游戏启动成功")
        except subprocess.CalledProcessError as e:
            print(f"启动龙之谷失败: {e}")

    @staticmethod
    def restart_game(device_serial: str):
        """重启龙之谷游戏"""
        package_name = ADBConfig.game_package
        try:
            # 先强制停止游戏
            subprocess.run(f'adb -s {device_serial} shell am force-stop {package_name}',
                           shell=True, check=True)
            # 再启动游戏
            ADBController.start_dragon_nest(device_serial)
            print("龙之谷游戏重启成功")
        except subprocess.CalledProcessError as e:
            print(f"重启龙之谷失败: {e}")

    @staticmethod
    def smart_adjust_view(device_serial: str, dx: float, dy: float, duration: int = 200):
        """
        智能视角调整（修改后方法）
        参数:
            dx: 水平方向偏移量(-1.0~1.0)
            dy: 垂直方向偏移量(-1.0~1.0)
        """
        width, height = ADBController.get_screen_resolution(device_serial)
        center = (width // 2, height // 2)
        # 限制偏移量范围
        dx = max(-1.0, min(1.0, dx))
        dy = max(-1.0, min(1.0, dy))
        # 计算目标点坐标并确保在屏幕范围内
        end_x = center[0] + int(dx * width * ADBController._sensitivity_settings['view'])
        end_y = center[1] + int(dy * height * ADBController._sensitivity_settings['view'])
        # 确保坐标在屏幕范围内
        end_x = max(0, min(width, end_x))
        end_y = max(0, min(height, end_y))

        # 动态调整滑动持续时间，增加随机性
        adjusted_duration = int(duration) + random.randint(-50, 50)
        adjusted_duration = max(100, min(adjusted_duration, 5000))  # 确保持续时间在有效范围内
        # 执行滑动操作
        ADBController.run_subprocess(
            device_serial,
            f'adb -s {device_serial} shell input touchscreen swipe {center[0]} {center[1]} {end_x} {end_y} {adjusted_duration}'
        )

    @staticmethod
    def get_operation_history(device_serial: str) -> List[Tuple]:
        """获取设备操作历史记录"""
        return ADBController._operation_history.get(device_serial, [])
