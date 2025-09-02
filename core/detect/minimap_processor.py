import cv2
import numpy as np

from cfg.action import directions
from utils.logger import GameLogger


class MinmapProcessor:
    def __init__(self):
        self.logger = GameLogger("MiniMap")

    def detect_monster(self, frame: np.ndarray):
        image = frame[75:75 + 215, 1600:1600 + 300].copy()
        # 1. 读取图像（替换为你的游戏截图路径）
        if image is None:
            raise FileNotFoundError("图片未找到，请检查路径")

        # 2. 转换为HSV色彩空间（更易筛选颜色）
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # 3. 定义红色HSV范围（需根据实际画面微调）
        lower_red = np.array([0, 120, 70])  # 低阈值（偏暗红色）
        upper_red = np.array([10, 255, 255])  # 高阈值（偏亮红色）
        mask1 = cv2.inRange(hsv, lower_red, upper_red)

        # 补充：红色可能跨HSV范围（0°和180°附近），再筛另一区间
        lower_red2 = np.array([170, 120, 70])
        upper_red2 = np.array([180, 255, 255])
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        mask = mask1 + mask2  # 合并两个红色区域

        # 4. 形态学操作（去噪点，让红色区域更完整）
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)  # 开运算（先腐蚀后膨胀）
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # 闭运算（先膨胀后腐蚀）

        # 5. 轮廓检测，筛选圆形（怪物特征）
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        monster_count = 0

        for cnt in contours:
            # 计算轮廓的圆形匹配度（轮廓面积与最小外接圆面积的比值）
            area = cv2.contourArea(cnt)
            (x, y), radius = cv2.minEnclosingCircle(cnt)
            circle_area = np.pi * radius ** 2
            if circle_area == 0:
                continue
            # 匹配度高（接近圆形）且面积在合理范围（过滤噪点）
            if 0.8 < area / circle_area < 1.2 and 3 < radius < 20:
                # 标记怪物位置
                monster_count += 1
                cv2.circle(image, (int(x), int(y)), int(radius), (0, 255, 0), 2)
                print(f"发现怪物！坐标：({int(x)}, {int(y)})，半径：{radius:.2f}")

        # 6. 显示结果（可选，用于调试）
        self.logger.debug(f"Monster Count: {monster_count}")
        return monster_count


    def detect_walkable_area(self, frame: np.ndarray):
        # 提取小地图区域
        minimap = frame[75:75+215, 1600:1600+300].copy()
        # 转换为灰度图
        gray = cv2.cvtColor(minimap, cv2.COLOR_BGR2GRAY)

        # 计算亮度统计
        mean, std = cv2.meanStdDev(gray)
        
        # 确保从数组中提取单个元素
        threshold = int(mean[0][0] + std[0][0])

        # 二值化处理
        _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)

        # 形态学闭运算
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        # 角色位置固定为几何中心
        center_x, center_y = closed.shape[1] // 2, closed.shape[0] // 2

        # 5. 8方向探测逻辑优化
        walkable_distances = [0] * 8  # 初始化为0距离

        for i, (dx, dy) in enumerate(directions):
            x, y = center_x, center_y
            distance = 0
            consecutive_black = 0  # 连续黑色区域计数
            
            # 忽略距离起始点15个像素的范围
            skip_distance = 15
            while skip_distance > 0:
                x += dx
                y += dy
                skip_distance -= 1
                
                # 强化边界检查（忽略边缘5像素）
                if not (5 <= x < 295 and 5 <= y < 210):
                    break

            if not (5 <= x < 295 and 5 <= y < 210):
                continue  # 如果超出边界，则跳过该方向

            while True:
                x += dx
                y += dy
                distance += 1
                
                # 强化边界检查（忽略边缘5像素）
                if not (5 <= x < 295 and 5 <= y < 210):
                    break
                    
                # 检查是否与墙体接触
                if closed[y, x] > 200:  # 接触到白色墙体
                    # 如果在起始点就接触墙体，直接标记不可走
                    if distance == 1:
                        walkable_distances[i] = 0
                    # 如果已积累足够连续黑色区域，标记为可走
                    elif consecutive_black >= 20:
                        walkable_distances[i] = distance
                    break
                
                # 检查连续黑色区域
                if closed[y, x] == 0:  # 黑色区域
                    consecutive_black += 1
                    continue
                
                # 遇到灰色区域停止
                break

            # 新增逻辑：只要distance大于30，都标记为可行走
            if distance > 30:
                walkable_distances[i] = distance

        # 打印调试信息
        direction_names = ['北', '东北', '东', '东南', '南', '西南', '西', '西北']
        debug_info = [f"{direction_names[i]}: {distance}" for i, distance in enumerate(walkable_distances)]
        self.logger.debug(f"Walkable distances (Debug): {', '.join(debug_info)}")

        return walkable_distances
