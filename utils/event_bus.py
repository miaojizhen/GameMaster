
from PyQt6.QtCore import QObject
from typing import Dict, List, Callable, Any


FRAME_UPDATE = "frame_update" #界面更新
DEVICE_STATE_CHANGE = "device_state_change"
WORKING_STATE_CHANGED = "working_state_change"  # 新增工作状态变更专用事件
LOG_UPDATE = "log_update" #日志更新


class EventBus(QObject):
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self, parent=None):
        super().__init__(parent)
        if not hasattr(self, 'subscribers'):
            self.subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_name: str, callback: Callable):
        """Subscribe to an event with a callback function"""
        if event_name not in self.subscribers:
            self.subscribers[event_name] = []
        if callback not in self.subscribers[event_name]:
            self.subscribers[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: Callable):
        """Unsubscribe from an event by callback function"""
        if event_name in self.subscribers:
            if callback in self.subscribers[event_name]:
                self.subscribers[event_name].remove(callback)
            if not self.subscribers[event_name]:
                del self.subscribers[event_name]

    def trigger(self, event_name: str, *args, **kwargs):
        """Trigger an event with optional arguments"""
        if event_name in self.subscribers:
            # Create a copy of the list to prevent issues if subscriptions change during iteration
            for callback in list(self.subscribers[event_name]):
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    print(f"Error executing callback for event {event_name}: {str(e)}")

    def clear(self):
        """Clear all event subscriptions"""
        self.subscribers.clear()

    def has_subscribers(self, event_name: str) -> bool:
        """Check if an event has any subscribers"""
        return event_name in self.subscribers and len(self.subscribers[event_name]) > 0