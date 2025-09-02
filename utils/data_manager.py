import json
import os
from typing import Union, IO


def save_data_to_json(file_path: str, data: Union[dict, list]) -> None:
    """
    将数据保存为 JSON 文件。

    :param file_path: JSON 文件的路径
    :param data: 要保存的数据（字典或列表）
    """
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as file:  # 明确以文本模式打开
            json.dump(data, file, ensure_ascii=False, indent=4)  # 确保 file 支持字符串写入
        print(f"数据已成功保存到 {file_path}")
    except Exception as e:
        print(f"保存数据时出错: {e}")


def load_data_from_json(file_path: str) -> Union[dict, list, None]:
    """
    从 JSON 文件中加载数据。

    :param file_path: JSON 文件的路径
    :return: 加载的数据（字典或列表）
    """
    try:
        if not os.path.exists(file_path):
            print(f"文件 {file_path} 不存在")
            return None
        with open(file_path, 'r', encoding='utf-8') as file:  # 明确以文本模式打开
            data = json.load(file)
        return data
    except Exception as e:
        print(f"加载数据时出错: {e}")
        return None
