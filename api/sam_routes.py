# -*- coding: utf-8 -*-
"""
SAM Demo API 路由

提供:
- 图像设置
- 点击分割
- 框选分割
- 文本分割
- 模型切换
- 掩膜矢量化处理
"""

import io
import base64
from typing import Optional

from fastapi import APIRouter, File, UploadFile, Request
from fastapi.responses import JSONResponse
import numpy as np
from PIL import Image

import config
from core.sam_predictor import get_sam_predictor, SAMPredictor
from core.processing import ProcessingPipeline, ProcessingConfig, ProcessingResult

router = APIRouter(prefix="/api/sam_demo", tags=["SAM Demo"])

# 全局预测器
_predictor: Optional[SAMPredictor] = None


def _get_predictor() -> SAMPredictor:
    """获取或初始化预测器"""
    global _predictor
    if _predictor is None:
        _predictor = get_sam_predictor()
    return _predictor


@router.post("/set_image")
async def sam_demo_set_image(
    image: UploadFile = File(..., description="要分割的图像 (PNG/JPG)")
):
    """设置要分割的图像"""
    try:
        predictor = _get_predictor()
        
        if not predictor.is_available:
            return JSONResponse({
                "success": False,
                "message": "SAM Demo 模块不可用"
            }, status_code=500)
        
        # 延迟加载模型
        if not predictor.is_loaded:
            print("🚀 首次使用 SAM Demo，正在加载 SAM 3 模型...")
            if not predictor.load_model(device=config.MODEL_DEVICE, version="sam3"):
                return JSONResponse({
                    "success": False,
                    "message": "SAM 3 模型加载失败"
                }, status_code=500)
        
        # 读取图像
        image_content = await image.read()
        pil_image = Image.open(io.BytesIO(image_content)).convert("RGB")
        image_array = np.array(pil_image)
        
        # 设置图像
        predictor.set_image(image_array)
        
        return JSONResponse({
            "success": True,
            "message": "图像已设置",
            "width": image_array.shape[1],
            "height": image_array.shape[0]
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"设置图像失败: {str(e)}"
        }, status_code=500)


@router.post("/segment")
async def sam_demo_segment(request: Request):
    """
    执行分割
    
    请求体格式:
    {
        "points": [[x1, y1], [x2, y2], ...],
        "labels": [1, 0, ...],
        "box": [x1, y1, x2, y2],
        "multimask": true
    }
    """
    try:
        predictor = _get_predictor()
        
        if not predictor.is_loaded or not predictor.has_image:
            return JSONResponse({
                "success": False,
                "message": "请先调用 /api/sam_demo/set_image 设置图像"
            }, status_code=400)
        
        data = await request.json()
        points = data.get("points")
        labels = data.get("labels")
        box = data.get("box")
        multimask = data.get("multimask", True)
        
        if points and labels:
            if box:
                result = predictor.predict_combined(
                    points=[tuple(p) for p in points],
                    labels=labels,
                    box=tuple(box) if box else None,
                    multimask=multimask
                )
            else:
                result = predictor.predict_point(
                    points=[tuple(p) for p in points],
                    labels=labels,
                    multimask=multimask
                )
        elif box:
            result = predictor.predict_box(
                box=tuple(box),
                multimask=not multimask
            )
        else:
            return JSONResponse({
                "success": False,
                "message": "请提供 points 或 box 参数"
            }, status_code=400)
        
        # 转换掩膜为 base64 - 更鲜艳的颜色
        masks_base64 = []
        colors = [
            (30, 144, 255, 200),   # 道奇蓝
            (255, 100, 50, 200),   # 橙红色
            (50, 255, 120, 200),   # 亮绿色
        ]
        
        for i, mask in enumerate(result["masks"]):
            color = colors[i % len(colors)]
            mask_b64 = predictor.mask_to_base64(mask, color)
            masks_base64.append({
                "mask": mask_b64,
                "score": result["scores"][i]
            })
        
        best_mask_b64 = predictor.mask_to_base64(
            result["best_mask"],
            (30, 144, 255, 220)  # 更显眼的蓝色
        )
        
        return JSONResponse({
            "success": True,
            "masks": masks_base64,
            "best_mask": best_mask_b64,
            "best_score": result["best_score"],
            "scores": result["scores"]
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"分割失败: {str(e)}"
        }, status_code=500)


@router.get("/status")
async def sam_demo_status():
    """获取 SAM Demo 状态"""
    predictor = _get_predictor()
    return JSONResponse(predictor.get_status())


@router.post("/switch_model")
async def sam_demo_switch_model(request: Request):
    """切换 SAM 模型版本"""
    try:
        predictor = _get_predictor()
        
        if not predictor.is_available:
            return JSONResponse({
                "success": False,
                "message": "SAM Demo 模块不可用"
            }, status_code=500)
        
        data = await request.json()
        model_version = data.get("model_version", "sam3")
        
        if model_version not in ["sam2", "sam3"]:
            return JSONResponse({
                "success": False,
                "message": "无效的模型版本，必须是 'sam2' 或 'sam3'"
            }, status_code=400)
        
        print(f"🔄 切换到 {model_version.upper()}...")
        
        if not predictor.switch_model(model_version, config.MODEL_DEVICE):
            return JSONResponse({
                "success": False,
                "message": f"{model_version.upper()} 模型加载失败"
            }, status_code=500)
        
        return JSONResponse({
            "success": True,
            "message": f"已切换到 {model_version.upper()}",
            "model_version": model_version
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"切换模型失败: {str(e)}"
        }, status_code=500)


@router.post("/segment_text")
async def sam_demo_segment_text(request: Request):
    """
    使用文本提示进行分割（SAM 3 独有）
    
    请求体格式:
    {
        "text": "cat",
        "box_threshold": 0.25,
        "text_threshold": 0.25
    }
    """
    try:
        predictor = _get_predictor()
        
        if not predictor.is_loaded or not predictor.has_image:
            return JSONResponse({
                "success": False,
                "message": "请先调用 /api/sam_demo/set_image 设置图像"
            }, status_code=400)
        
        data = await request.json()
        text_prompt = data.get("text", "")
        box_threshold = data.get("box_threshold", 0.25)
        text_threshold = data.get("text_threshold", 0.25)
        
        if not text_prompt:
            return JSONResponse({
                "success": False,
                "message": "请提供 text 参数"
            }, status_code=400)
        
        result = predictor.predict_text(
            text_prompt=text_prompt,
            box_threshold=box_threshold,
            text_threshold=text_threshold
        )
        
        if not result.get("masks"):
            return JSONResponse({
                "success": False,
                "message": result.get("message", f"未检测到 '{text_prompt}'"),
                "count": 0
            })
        
        # 类别颜色映射 - 更鲜艳的颜色
        category_colors = {
            '建筑物': (139, 92, 246, 200), '道路': (59, 130, 246, 200),
            '水体': (6, 182, 212, 200), '植被': (34, 197, 94, 200),
            '汽车': (245, 158, 11, 200), '卡车': (249, 115, 22, 200),
            'car': (245, 158, 11, 200), 'truck': (249, 115, 22, 200),
            'person': (236, 72, 153, 200), 'cat': (168, 85, 247, 200),
            'building': (139, 92, 246, 200), 'road': (59, 130, 246, 200),
            'water': (6, 182, 212, 200), 'vegetation': (34, 197, 94, 200),
            'tree': (22, 163, 74, 200), 'grass': (74, 222, 128, 200),
        }
        default_color = (139, 92, 246, 200)
        
        masks_base64 = []
        labels = result.get("labels", [])
        
        for i, mask in enumerate(result["masks"]):
            label = labels[i] if i < len(labels) else ''
            color = category_colors.get(label, default_color)
            mask_b64 = predictor.mask_to_base64(mask, color)
            masks_base64.append({
                "mask": mask_b64,
                "score": result["scores"][i],
                "box": result["boxes"][i] if result.get("boxes") else None,
                "label": label
            })
        
        combined_b64 = None
        if result.get("combined_mask") is not None:
            combined_b64 = predictor.mask_to_base64(
                result["combined_mask"],
                (30, 144, 255, 220)  # 更显眼的蓝色
            )
        
        return JSONResponse({
            "success": True,
            "text": text_prompt,
            "count": result["count"],
            "masks": masks_base64,
            "combined_mask": combined_b64,
            "best_score": result["best_score"],
            "boxes": result.get("boxes", []),
            "labels": result.get("labels", []),
            "categories": result.get("categories", [])
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"文本分割失败: {str(e)}"
        }, status_code=500)


# ==================== 矢量化处理 API ====================

# 全局处理管道实例
_pipeline: Optional[ProcessingPipeline] = None


def _get_pipeline() -> ProcessingPipeline:
    """获取或初始化处理管道"""
    global _pipeline
    if _pipeline is None:
        _pipeline = ProcessingPipeline()
    return _pipeline


@router.post("/vectorize")
async def sam_demo_vectorize(request: Request):
    """
    将 SAM 分割结果矢量化为 GeoJSON
    
    请求体格式:
    {
        "mask_index": 0,                    # 使用哪个掩膜 (0=best_mask, 1,2,3...=候选掩膜)
        "label": "building",                # 标签名称
        "processing_config": {              # 可选: 处理配置
            "min_area_pixels": 100,
            "simplify_tolerance": 1.0,
            "smooth_iterations": 2,
            "regularize_enabled": false
        },
        "geo_transform": [x_origin, pixel_width, 0, y_origin, 0, -pixel_height]  # 可选: 地理变换
    }
    
    返回:
    {
        "success": true,
        "geojson": { ... },
        "feature_count": 1,
        "quality_report": { ... }
    }
    """
    try:
        predictor = _get_predictor()
        pipeline = _get_pipeline()
        
        if not predictor.is_loaded or not predictor.has_image:
            return JSONResponse({
                "success": False,
                "message": "请先分割图像"
            }, status_code=400)
        
        # 获取最近的分割结果
        demo = predictor._demo
        if demo is None or not hasattr(demo, '_last_masks') or demo._last_masks is None:
            return JSONResponse({
                "success": False,
                "message": "没有可用的分割结果，请先执行分割"
            }, status_code=400)
        
        data = await request.json()
        mask_index = data.get("mask_index", 0)
        label = data.get("label", "detected")
        processing_config = data.get("processing_config", {})
        geo_transform = data.get("geo_transform")
        
        # 获取掩膜
        if mask_index == 0:
            mask = demo._last_best_mask
        else:
            if mask_index > len(demo._last_masks):
                return JSONResponse({
                    "success": False,
                    "message": f"无效的 mask_index: {mask_index}"
                }, status_code=400)
            mask = demo._last_masks[mask_index - 1]
        
        if mask is None:
            return JSONResponse({
                "success": False,
                "message": "掩膜数据为空"
            }, status_code=400)
        
        # 创建处理配置
        config = ProcessingConfig.from_dict(processing_config) if processing_config else ProcessingConfig()
        
        # 处理地理变换
        transform = None
        if geo_transform and len(geo_transform) == 6:
            try:
                from rasterio.transform import Affine
                transform = Affine(
                    geo_transform[1], geo_transform[2], geo_transform[0],
                    geo_transform[4], geo_transform[5], geo_transform[3]
                )
            except ImportError:
                pass
        
        # 执行处理管道
        result = pipeline.process(
            mask=mask.astype(np.uint8),
            config=config,
            transform=transform,
            label=label,
            score=float(demo._last_best_score) if hasattr(demo, '_last_best_score') else 1.0
        )
        
        if not result.success:
            return JSONResponse({
                "success": False,
                "message": result.message,
                "processing_log": result.processing_log
            }, status_code=400)
        
        response_data = {
            "success": True,
            "message": result.message,
            "geojson": result.geojson,
            "feature_count": result.feature_count,
            "processing_log": result.processing_log
        }
        
        if result.quality_report:
            response_data["quality_report"] = result.quality_report.to_dict()
        
        return JSONResponse(response_data)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"矢量化失败: {str(e)}"
        }, status_code=500)


@router.post("/segment_and_vectorize")
async def sam_demo_segment_and_vectorize(request: Request):
    """
    分割并矢量化 - 一步完成分割和矢量化处理
    
    请求体格式:
    {
        "mode": "point" | "box" | "text",
        
        # 点模式参数
        "points": [[x1, y1], [x2, y2], ...],
        "labels": [1, 0, ...],
        
        # 框模式参数
        "box": [x1, y1, x2, y2],
        
        # 文本模式参数
        "text": "building",
        "box_threshold": 0.25,
        "text_threshold": 0.25,
        
        # 通用参数
        "label": "building",                # 输出标签
        "processing_preset": "buildings",   # 预设: buildings, roads, water, default
        "processing_config": { ... },       # 自定义配置 (覆盖预设)
        "geo_transform": [...],             # 地理变换
        "return_mask_image": true           # 是否返回掩膜图像
    }
    """
    try:
        predictor = _get_predictor()
        pipeline = _get_pipeline()
        
        if not predictor.is_loaded or not predictor.has_image:
            return JSONResponse({
                "success": False,
                "message": "请先调用 /api/sam_demo/set_image 设置图像"
            }, status_code=400)
        
        data = await request.json()
        mode = data.get("mode", "point")
        label = data.get("label", "detected")
        processing_preset = data.get("processing_preset", "default")
        processing_config = data.get("processing_config", {})
        geo_transform = data.get("geo_transform")
        return_mask_image = data.get("return_mask_image", False)
        
        # 1. 执行分割
        segment_result = None
        
        if mode == "point":
            points = data.get("points")
            labels = data.get("labels")
            box = data.get("box")
            
            if not points or not labels:
                return JSONResponse({
                    "success": False,
                    "message": "点模式需要 points 和 labels 参数"
                }, status_code=400)
            
            if box:
                segment_result = predictor.predict_combined(
                    points=[tuple(p) for p in points],
                    labels=labels,
                    box=tuple(box),
                    multimask=True
                )
            else:
                segment_result = predictor.predict_point(
                    points=[tuple(p) for p in points],
                    labels=labels,
                    multimask=True
                )
                
        elif mode == "box":
            box = data.get("box")
            if not box:
                return JSONResponse({
                    "success": False,
                    "message": "框模式需要 box 参数"
                }, status_code=400)
            segment_result = predictor.predict_box(box=tuple(box), multimask=False)
            
        elif mode == "text":
            text = data.get("text")
            if not text:
                return JSONResponse({
                    "success": False,
                    "message": "文本模式需要 text 参数"
                }, status_code=400)
            segment_result = predictor.predict_text(
                text_prompt=text,
                box_threshold=data.get("box_threshold", 0.25),
                text_threshold=data.get("text_threshold", 0.25)
            )
        else:
            return JSONResponse({
                "success": False,
                "message": f"无效的 mode: {mode}"
            }, status_code=400)
        
        # 检查分割结果
        if not segment_result or not segment_result.get("masks"):
            return JSONResponse({
                "success": False,
                "message": segment_result.get("message", "分割未检测到目标")
            })
        
        # 2. 获取掩膜
        if mode == "text":
            # 文本模式: 使用合并掩膜或第一个掩膜
            mask = segment_result.get("combined_mask")
            if mask is None and segment_result["masks"]:
                mask = segment_result["masks"][0]
            score = segment_result.get("best_score", 1.0)
        else:
            mask = segment_result["best_mask"]
            score = segment_result["best_score"]
        
        # 3. 创建处理配置
        if processing_preset == "buildings":
            config = ProcessingConfig.for_buildings()
        elif processing_preset == "roads":
            config = ProcessingConfig.for_roads()
        elif processing_preset == "water":
            config = ProcessingConfig.for_water()
        else:
            config = ProcessingConfig()
        
        # 应用自定义配置
        if processing_config:
            for key, value in processing_config.items():
                if hasattr(config, key):
                    setattr(config, key, value)
        
        # 4. 处理地理变换
        transform = None
        if geo_transform and len(geo_transform) == 6:
            try:
                from rasterio.transform import Affine
                transform = Affine(
                    geo_transform[1], geo_transform[2], geo_transform[0],
                    geo_transform[4], geo_transform[5], geo_transform[3]
                )
            except ImportError:
                pass
        
        # 5. 执行处理管道
        result = pipeline.process(
            mask=mask.astype(np.uint8),
            config=config,
            transform=transform,
            label=label,
            score=float(score)
        )
        
        if not result.success:
            return JSONResponse({
                "success": False,
                "message": result.message,
                "processing_log": result.processing_log
            }, status_code=400)
        
        # 6. 构建响应
        response_data = {
            "success": True,
            "message": result.message,
            "mode": mode,
            "label": label,
            "score": float(score),
            "geojson": result.geojson,
            "feature_count": result.feature_count,
            "processing_log": result.processing_log
        }
        
        if result.quality_report:
            response_data["quality_report"] = result.quality_report.to_dict()
        
        # 可选: 返回掩膜图像
        if return_mask_image:
            response_data["mask_image"] = predictor.mask_to_base64(
                mask, (0, 120, 255, 180)
            )
        
        return JSONResponse(response_data)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"分割矢量化失败: {str(e)}"
        }, status_code=500)


@router.post("/batch_vectorize")
async def sam_demo_batch_vectorize(request: Request):
    """
    批量矢量化多个掩膜
    
    请求体格式:
    {
        "masks": ["base64_mask1", "base64_mask2", ...],  # Base64 编码的掩膜
        "labels": ["building", "road", ...],            # 各掩膜的标签
        "processing_preset": "default",
        "processing_config": { ... },
        "geo_transform": [...],
        "merge_result": false                           # 是否合并所有结果
    }
    """
    try:
        pipeline = _get_pipeline()
        
        data = await request.json()
        masks_b64 = data.get("masks", [])
        labels = data.get("labels", [])
        processing_preset = data.get("processing_preset", "default")
        processing_config = data.get("processing_config", {})
        geo_transform = data.get("geo_transform")
        merge_result = data.get("merge_result", False)
        
        if not masks_b64:
            return JSONResponse({
                "success": False,
                "message": "请提供 masks 参数"
            }, status_code=400)
        
        # 解码掩膜
        masks = []
        for i, mask_b64 in enumerate(masks_b64):
            try:
                mask_bytes = base64.b64decode(mask_b64)
                mask_img = Image.open(io.BytesIO(mask_bytes))
                mask_array = np.array(mask_img)
                
                # 转换为二值掩膜
                if len(mask_array.shape) == 3:
                    mask_array = mask_array[:, :, 0]  # 取第一个通道
                mask_array = (mask_array > 127).astype(np.uint8)
                masks.append(mask_array)
            except Exception as e:
                return JSONResponse({
                    "success": False,
                    "message": f"解码掩膜 {i} 失败: {str(e)}"
                }, status_code=400)
        
        # 补齐标签
        while len(labels) < len(masks):
            labels.append("detected")
        
        # 创建处理配置
        if processing_preset == "buildings":
            config = ProcessingConfig.for_buildings()
        elif processing_preset == "roads":
            config = ProcessingConfig.for_roads()
        elif processing_preset == "water":
            config = ProcessingConfig.for_water()
        else:
            config = ProcessingConfig()
        
        if processing_config:
            for key, value in processing_config.items():
                if hasattr(config, key):
                    setattr(config, key, value)
        
        # 处理地理变换
        transform = None
        if geo_transform and len(geo_transform) == 6:
            try:
                from rasterio.transform import Affine
                transform = Affine(
                    geo_transform[1], geo_transform[2], geo_transform[0],
                    geo_transform[4], geo_transform[5], geo_transform[3]
                )
            except ImportError:
                pass
        
        # 批量处理
        result = pipeline.process_batch(
            masks=masks,
            config=config,
            transform=transform,
            labels=labels,
            scores=[1.0] * len(masks)
        )
        
        if not result.success:
            return JSONResponse({
                "success": False,
                "message": result.message,
                "processing_log": result.processing_log
            }, status_code=400)
        
        response_data = {
            "success": True,
            "message": result.message,
            "geojson": result.geojson,
            "feature_count": result.feature_count,
            "processing_log": result.processing_log
        }
        
        if result.quality_report:
            response_data["quality_report"] = result.quality_report.to_dict()
        
        return JSONResponse(response_data)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"批量矢量化失败: {str(e)}"
        }, status_code=500)


@router.get("/processing_presets")
async def get_processing_presets():
    """获取可用的处理预设配置"""
    return JSONResponse({
        "presets": {
            "default": ProcessingConfig().to_dict(),
            "buildings": ProcessingConfig.for_buildings().to_dict(),
            "roads": ProcessingConfig.for_roads().to_dict(),
            "water": ProcessingConfig.for_water().to_dict()
        },
        "description": {
            "default": "默认配置，适用于一般地物提取",
            "buildings": "建筑物提取优化，启用直角化",
            "roads": "道路提取优化，更多平滑迭代",
            "water": "水体提取优化，更大简化容差"
        }
    })


# 导出路由
sam_router = router
