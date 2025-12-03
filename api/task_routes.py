# -*- coding: utf-8 -*-
"""
任务管理 API 路由

提供:
- 任务状态查询
- 进度流式推送
"""

import json
import asyncio
from fastapi import APIRouter
from fastapi.responses import JSONResponse, StreamingResponse

from core.task_manager import task_manager, progress_state

router = APIRouter(prefix="/api", tags=["任务管理"])


@router.get("/test_task_api")
async def test_task_api():
    """测试任务 API 是否注册成功"""
    return JSONResponse({
        "success": True, 
        "message": "任务 API 已注册", 
        "tasks": list(task_manager.tasks.keys())
    })


@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """
    获取任务状态和进度
    """
    print(f"🔍 收到任务查询请求: {task_id}")
    task = task_manager.get_task(task_id)
    
    if task is None:
        return JSONResponse({
            "success": False,
            "message": f"任务不存在: {task_id}"
        }, status_code=404)
    
    response = {
        "success": True,
        "task_id": task_id,
        "status": task["status"],
        "progress": task["progress"],
        "stage": task["stage"],
        "message": task["message"]
    }
    
    if task["status"] == "completed" and task["result"]:
        response["result"] = task["result"]
    
    if task["status"] == "failed":
        response["error"] = task["error"]
    
    return JSONResponse(response)


@router.get("/progress")
async def get_progress():
    """获取当前进度状态"""
    return JSONResponse(progress_state.to_dict())


@router.get("/progress/stream")
async def progress_stream():
    """SSE 进度流"""
    async def event_generator():
        last_state = None
        while True:
            current_state = json.dumps(progress_state.to_dict())
            
            # 只在状态变化时发送
            if current_state != last_state:
                yield f"data: {current_state}\n\n"
                last_state = current_state
            
            # 如果完成或出错，发送最后一次并退出
            if progress_state.is_complete or progress_state.error:
                await asyncio.sleep(0.1)
                yield f"data: {json.dumps(progress_state.to_dict())}\n\n"
                break
            
            await asyncio.sleep(0.2)  # 每200ms检查一次
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# 导出路由
task_router = router
