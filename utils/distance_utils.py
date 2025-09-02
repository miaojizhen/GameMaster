# 距离解析工具模块
"""
距离解析工具模块，提供从原始文本提取数字距离值的功能
遵循项目规范中的类型安全最佳实践和模块化设计原则
"""
import logging

def extract_numeric_distance(text: str, default: int = 0) -> int:
    """
    从包含非数字字符的文本中提取纯数字距离值
    
    Args:
        text: 原始文本（例如'51M', '100M'）
        default: 默认值（解析失败时返回）
        
    Returns:
        int: 提取后的纯数字整数值
    """
    try:
        if not text:
            return default
            
        # 移除所有非数字字符
        numeric_text = ''.join(c for c in text if c.isdigit())
        
        if not numeric_text:
            return default
            
        # 转换为整数
        return int(numeric_text)
        
    except ValueError as e:
        logging.warning(f"距离解析失败：{text} - {e}")
        return default