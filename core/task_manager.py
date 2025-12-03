# -*- coding: utf-8 -*-
"""
任务管理器和进度状态

提供:
- ProgressState: 进度状态管理
- TaskManager: 异步任务管理
"""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Dict, Any, Optional


class ProgressState:
    """全局进度状态"""
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """重置进度状态"""
        self.stage = ""           # 当前阶段
        self.stage_progress = 0   # 当前阶段进度 (0-100)
        self.overall_progress = 0 # 总体进度 (0-100)
        self.message = ""         # 进度消息
        self.total_tiles = 0      # 总分块数
        self.current_tile = 0     # 当前分块
        self.total_targets = 0    # 总目标数
        self.current_target = 0   # 当前目标
        self.is_running = False   # 是否正在运行
        self.is_complete = False  # 是否完成
        self.error = None         # 错误信息
    
    def update(self, **kwargs):
        """更新进度状态"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "stage": self.stage,
            "stage_progress": self.stage_progress,
            "overall_progress": self.overall_progress,
            "message": self.message,
            "total_tiles": self.total_tiles,
            "current_tile": self.current_tile,
            "total_targets": self.total_targets,
            "current_target": self.current_target,
            "is_running": self.is_running,
            "is_complete": self.is_complete,
            "error": self.error
        }


class TaskManager:
    """管理后台任务"""
    
    def __init__(self, max_workers: int = 2):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.lock = threading.Lock()
    
    def create_task(self) -> str:
        """创建新任务，返回任务 ID"""
        task_id = str(uuid.uuid4())[:8]
        with self.lock:
            self.tasks[task_id] = {
                "id": task_id,
                "status": "pending",  # pending, running, completed, failed
                "progress": 0,
                "stage": "",
                "message": "等待处理...",
                "result": None,
                "error": None,
                "created_at": datetime.now().isoformat()
            }
        print(f"📋 创建任务: {task_id}, 当前任务数: {len(self.tasks)}")
        return task_id
    
    def update_task(self, task_id: str, **kwargs):
        """更新任务状态"""
        with self.lock:
            if task_id in self.tasks:
                self.tasks[task_id].update(kwargs)
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        with self.lock:
            task = self.tasks.get(task_id, None)
            if task is None:
                print(f"⚠️ 任务不存在: {task_id}, 当前任务列表: {list(self.tasks.keys())}")
                return None
            else:
                print(f"📋 查询任务: {task_id}, 状态: {task['status']}, 进度: {task['progress']}%")
                return dict(task)  # 返回浅拷贝
    
    def remove_task(self, task_id: str):
        """移除任务"""
        with self.lock:
            if task_id in self.tasks:
                del self.tasks[task_id]
    
    def cleanup_old_tasks(self, max_age_seconds: int = 300):
        """清理超过指定时间的已完成任务"""
        now = datetime.now()
        with self.lock:
            to_remove = []
            for task_id, task in self.tasks.items():
                if task["status"] in ["completed", "failed"]:
                    created = datetime.fromisoformat(task["created_at"])
                    if (now - created).total_seconds() > max_age_seconds:
                        to_remove.append(task_id)
            for task_id in to_remove:
                del self.tasks[task_id]
    
    def submit(self, fn, *args, **kwargs):
        """提交任务到线程池"""
        return self.executor.submit(fn, *args, **kwargs)
    
    def shutdown(self, wait: bool = True):
        """关闭线程池"""
        self.executor.shutdown(wait=wait)


# 全局实例
progress_state = ProgressState()
task_manager = TaskManager()
