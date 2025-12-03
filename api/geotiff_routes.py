# -*- coding: utf-8 -*-
"""
GeoTIFF 处理 API 路由

提供:
- GeoTIFF 上传和处理
- 分割和矢量化
- GeoJSON 导出
- 数据处理管道集成
"""

import io
import base64
from datetime import datetime
from pathlib import Path
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, File, UploadFile, Form, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
import numpy as np
from PIL import Image

import config
from core.sam_predictor import get_sam_predictor
from core.geotiff_processor import geotiff_processor, GEOTIFF_AVAILABLE
from core.task_manager import task_manager
from core.processing import ProcessingPipeline, ProcessingConfig, ProcessingResult

router = APIRouter(prefix="/api", tags=["GeoTIFF"])

# 全局处理管道实例
_pipeline: Optional[ProcessingPipeline] = None

# 线程池用于执行耗时任务
_executor = ThreadPoolExecutor(max_workers=2)

def _get_pipeline() -> ProcessingPipeline:
    """获取或初始化处理管道"""
    global _pipeline
    if _pipeline is None:
        _pipeline = ProcessingPipeline()
    return _pipeline

# 存储最后一次分割的掩膜结果
last_segment_result = {
    "masks": None,
    "labels": None,
    "scores": None
}


def _process_masks_with_pipeline(
    masks: list,
    labels: list = None,
    scores: list = None,
    processing_preset: str = "default",
    processing_config: dict = None
) -> tuple:
    """
    使用数据处理管道处理掩膜并生成 GeoJSON
    
    Args:
        masks: 掩膜列表
        labels: 标签列表
        scores: 分数列表
        processing_preset: 处理预设 (buildings, roads, water, default)
        processing_config: 自定义处理配置
        
    Returns:
        (geojson, pipeline_result) 元组
    """
    pipeline = _get_pipeline()
    
    # 根据预设创建配置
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
        print(f"📋 收到的处理配置: {processing_config}")
        for key, value in processing_config.items():
            # 字段名映射（前端 -> 后端）
            key_mapping = {
                'regularize_threshold': 'regularize_angle_threshold',
                'smooth_factor': 'smooth_iterations',  # 如果需要
            }
            actual_key = key_mapping.get(key, key)
            
            if hasattr(config, actual_key):
                # 特殊处理：前端传来的百分比转换为小数
                if actual_key == 'overlap_threshold' and value > 1:
                    value = value / 100.0
                setattr(config, actual_key, value)
                print(f"   设置 {actual_key} = {value}")
    
    # 打印关键配置
    print(f"🔧 最终配置: regularize_enabled={config.regularize_enabled}, simplify_tolerance={config.simplify_tolerance}")
    
    # 获取地理变换信息
    transform = None
    if geotiff_processor.geotransform is not None:
        try:
            from rasterio.transform import Affine
            gt = geotiff_processor.geotransform
            
            # 如果是降采样的图像，使用调整后的 transform
            if geotiff_processor.is_downsampled and hasattr(geotiff_processor, '_original_transform'):
                original_t = geotiff_processor._original_transform
                scale = geotiff_processor.scale_factor
                # 调整像素大小以匹配降采样后的掩膜
                transform = Affine(
                    original_t.a * scale,
                    original_t.b,
                    original_t.c,
                    original_t.d,
                    original_t.e * scale,
                    original_t.f
                )
            elif hasattr(gt, 'a'):
                # 已经是 Affine 对象
                transform = gt
            else:
                # GDAL 格式的 tuple
                transform = Affine(gt[1], gt[2], gt[0], gt[4], gt[5], gt[3])
        except ImportError:
            pass
    
    # 补齐标签和分数
    if labels is None:
        labels = ["detected"] * len(masks)
    if scores is None:
        scores = [1.0] * len(masks)
    
    # 批量处理所有掩膜
    all_features = []
    all_logs = []
    combined_result = None
    
    for i, (mask, label, score) in enumerate(zip(masks, labels, scores)):
        # 处理单个掩膜
        result = pipeline.process(
            mask=mask.astype(np.uint8),
            config=config,
            transform=transform,
            label=label,
            score=float(score)
        )
        
        if result.success and result.geojson:
            # 合并特征
            for feature in result.geojson.get("features", []):
                feature["properties"]["mask_index"] = i
                feature["properties"]["original_label"] = label
                all_features.append(feature)
            
            all_logs.extend(result.processing_log)
            combined_result = result  # 保留最后一个用于质量报告
    
    # 构建最终 GeoJSON
    # 确定输出 CRS
    output_crs = "EPSG:4326"
    if geotiff_processor.transformer is None and geotiff_processor.crs:
        # 没有转换器，使用原始 CRS
        output_crs = geotiff_processor.crs
    
    # 如果需要转换到 WGS84
    if geotiff_processor.transformer:
        for feature in all_features:
            if feature.get("geometry"):
                feature["geometry"] = geotiff_processor.transform_geometry_to_wgs84(
                    feature["geometry"]
                )
    
    # ========== 关键：全局重叠消除 ==========
    # 单个掩膜处理只在掩膜内部消除重叠，这里需要对所有要素做跨掩膜的重叠消除
    if config.remove_overlaps if hasattr(config, 'remove_overlaps') else True:
        if len(all_features) > 1:
            print(f"\n========== 全局重叠消除（跨掩膜）==========")
            print(f"  处理前: {len(all_features)} 个要素")
            
            from core.processing.topology_processor import TopologyProcessor
            topology_processor = TopologyProcessor()
            
            overlap_threshold = getattr(config, 'overlap_threshold', 0.3)
            all_features, overlap_issues = topology_processor.process(
                all_features,
                check_topology=False,  # 单个掩膜处理时已检查
                fix_topology=False,    # 单个掩膜处理时已修复
                compute_attributes=False,  # 单个掩膜处理时已计算
                check_overlap=True,
                merge_overlapping=False,
                remove_overlaps=True,
                overlap_threshold=overlap_threshold
            )
            
            print(f"  处理后: {len(all_features)} 个要素")
            print(f"========== 全局重叠消除完成 ==========\n")
    
    geojson = {
        "type": "FeatureCollection",
        "crs": {
            "type": "name",
            "properties": {
                "name": output_crs
            }
        },
        "features": all_features,
        "processing_info": {
            "pipeline_version": "1.0",
            "preset": processing_preset,
            "total_masks": len(masks),
            "total_features": len(all_features)
        }
    }
    
    # 更新 combined_result 的日志
    if combined_result:
        combined_result.processing_log = all_logs
        combined_result.feature_count = len(all_features)
    
    return geojson, combined_result


@router.post("/sam_demo/upload_geotiff")
async def sam_demo_upload_geotiff(
    file: UploadFile = File(...),
    processing_mode: str = Form(default="auto", description="处理模式: auto/downsample/tiling")
):
    """
    上传 GeoTIFF 文件用于 SAM 分割
    
    处理模式:
    - auto: 自动选择（小文件直接加载，大文件降采样）
    - downsample: 降采样模式（快速，精度较低，适合预览）
    - tiling: 分块模式（慢，精度高，适合精确分割）
    """
    if not GEOTIFF_AVAILABLE:
        return JSONResponse({
            "success": False,
            "message": "GeoTIFF 支持不可用，请安装 rasterio"
        }, status_code=500)
    
    try:
        filename = file.filename.lower()
        if not (filename.endswith('.tif') or filename.endswith('.tiff')):
            return JSONResponse({
                "success": False,
                "message": "请上传 .tif 或 .tiff 格式的文件"
            }, status_code=400)
        
        # 保存临时文件
        temp_dir = config.RASTER_TEMP_DIR
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        temp_path = temp_dir / f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        print(f"📁 GeoTIFF 已保存: {temp_path}")
        print(f"📊 处理模式: {processing_mode}")
        
        # 处理大型文件
        rgb_image, geo_info = geotiff_processor.process_large_geotiff(
            str(temp_path), 
            mode=processing_mode
        )
        
        # 设置图像到预测器
        predictor = get_sam_predictor()
        if not predictor.is_loaded:
            predictor.load_model(device=config.MODEL_DEVICE, version="sam3")
        predictor.set_image(rgb_image)
        
        # 转换预览图为 base64
        preview = Image.fromarray(rgb_image)
        preview_scale = geo_info.get("preview_scale", geo_info.get("scale_factor", 1.0))
        
        buffer = io.BytesIO()
        preview.save(buffer, format='JPEG', quality=85)
        preview_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        map_bounds = geotiff_processor.get_map_bounds()
        
        response_data = {
            "success": True,
            "message": "GeoTIFF 加载成功",
            "preview": preview_b64,
            "geo_info": geo_info,
            "map_bounds": map_bounds,
            "original_size": geo_info.get("original_size", {
                "width": rgb_image.shape[1],
                "height": rgb_image.shape[0]
            }),
            "display_size": {
                "width": rgb_image.shape[1],
                "height": rgb_image.shape[0]
            },
            "preview_scale": preview_scale,
            "processing_mode": geo_info.get("processing_mode", processing_mode),
            "is_large_file": geo_info.get("is_downsampled", False) or geo_info.get("processing_mode") == "tiling",
            "temp_file": str(temp_path)
        }
        
        # 分块模式额外信息
        if geo_info.get("processing_mode") == "tiling":
            response_data["tile_info"] = {
                "tile_count": geo_info.get("tile_count"),
                "tile_size": geo_info.get("tile_size"),
                "tile_overlap": geo_info.get("tile_overlap")
            }
        
        return JSONResponse(response_data)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"GeoTIFF 处理失败: {str(e)}"
        }, status_code=500)


@router.post("/sam_demo/segment_geotiff")
async def sam_demo_segment_geotiff(request: Request):
    """
    对 GeoTIFF 进行文本分割，返回 GeoJSON 结果
    
    支持两种模式:
    1. 简单模式 (use_pipeline=false): 使用原有的简单矢量化
    2. 管道模式 (use_pipeline=true): 使用完整的四阶段数据处理管道
    
    请求体:
    {
        "text": "building",
        "box_threshold": 0.25,
        "text_threshold": 0.25,
        "output_geojson": true,
        "simplify_tolerance": null,
        "use_pipeline": true,              # 是否使用处理管道
        "processing_preset": "buildings",  # 预设: buildings, roads, water, default
        "processing_config": {             # 自定义处理配置
            "min_area_pixels": 100,
            "simplify_tolerance": 1.0,
            "smooth_iterations": 2,
            "regularize_enabled": false
        }
    }
    """
    global last_segment_result
    
    if not GEOTIFF_AVAILABLE:
        return JSONResponse({
            "success": False,
            "message": "GeoTIFF 支持不可用"
        }, status_code=500)
    
    try:
        predictor = get_sam_predictor()
        
        if not predictor.is_loaded or not predictor.has_image:
            return JSONResponse({
                "success": False,
                "message": "请先上传 GeoTIFF 文件"
            }, status_code=400)
        
        data = await request.json()
        text_prompt = data.get("text", "")
        box_threshold = data.get("box_threshold", 0.25)
        text_threshold = data.get("text_threshold", 0.25)
        output_geojson = data.get("output_geojson", True)
        simplify_tolerance = data.get("simplify_tolerance", None)
        
        # 处理管道相关参数
        use_pipeline = data.get("use_pipeline", False)  # 默认禁用处理管道，让用户手动触发标准化处理
        processing_preset = data.get("processing_preset", "default")
        processing_config = data.get("processing_config", {})
        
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
        
        # 保存分割结果
        last_segment_result = {
            "masks": result["masks"],
            "labels": result.get("labels"),
            "scores": result.get("scores")
        }
        
        response_data = {
            "success": True,
            "text": text_prompt,
            "count": result["count"],
            "labels": result.get("labels", []),
            "categories": result.get("categories", [])
        }
        
        # 生成 GeoJSON
        if output_geojson and geotiff_processor.geotransform is not None:
            try:
                if use_pipeline:
                    # 使用完整的数据处理管道
                    geojson, pipeline_result = _process_masks_with_pipeline(
                        masks=result["masks"],
                        labels=result.get("labels"),
                        scores=result.get("scores"),
                        processing_preset=processing_preset,
                        processing_config=processing_config
                    )
                    response_data["geojson"] = geojson
                    response_data["has_geo_coords"] = True
                    response_data["pipeline_used"] = True
                    
                    # 添加处理管道的质量报告
                    if pipeline_result and pipeline_result.quality_report:
                        response_data["quality_report"] = pipeline_result.quality_report.to_dict()
                    if pipeline_result:
                        response_data["processing_log"] = pipeline_result.processing_log
                else:
                    # 使用原有的简单矢量化 - 默认不简化 (simplify_tolerance=0)
                    geojson = geotiff_processor.masks_to_geojson(
                        masks=result["masks"],
                        labels=result.get("labels"),
                        scores=result.get("scores"),
                        simplify_tolerance=0  # 分割时不简化，保持原始精度
                    )
                    response_data["geojson"] = geojson
                    response_data["has_geo_coords"] = True
                    response_data["pipeline_used"] = False
                
                # 保存 GeoJSON 文件
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                geojson_filename = f"segment_{text_prompt}_{timestamp}.geojson"
                geojson_path = config.GEOJSON_DIR / geojson_filename
                geotiff_processor.save_geojson(geojson, str(geojson_path))
                response_data["geojson_file"] = str(geojson_path)
                
            except Exception as e:
                print(f"⚠️ GeoJSON 生成失败: {e}")
                import traceback
                traceback.print_exc()
                response_data["has_geo_coords"] = False
                response_data["geojson_error"] = str(e)
        else:
            response_data["has_geo_coords"] = False
        
        # 生成掩膜预览 - 更鲜艳的颜色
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
        
        response_data["masks"] = masks_base64
        response_data["boxes"] = result.get("boxes", [])
        response_data["best_score"] = result["best_score"]
        
        if result.get("combined_mask") is not None:
            response_data["combined_mask"] = predictor.mask_to_base64(
                result["combined_mask"],
                (30, 144, 255, 220)  # 更显眼的蓝色
            )
        
        return JSONResponse(response_data)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"GeoTIFF 分割失败: {str(e)}"
        }, status_code=500)


@router.get("/sam_demo/download_geojson/{filename}")
async def download_geojson(filename: str):
    """下载 GeoJSON 文件"""
    file_path = config.GEOJSON_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/geo+json"
    )


@router.post("/geotiff/regenerate-geojson")
async def regenerate_geojson(request: Request):
    """
    根据新的处理参数重新生成 GeoJSON
    
    请求体:
    {
        "simplify_tolerance": 1.0,          # 简化容差（仅简单模式）
        "use_pipeline": true,               # 是否使用处理管道
        "processing_preset": "buildings",   # 预设
        "processing_config": { ... }        # 自定义配置
    }
    """
    global last_segment_result
    
    if not GEOTIFF_AVAILABLE:
        return JSONResponse({
            "success": False,
            "message": "GeoTIFF 支持不可用"
        }, status_code=500)
    
    try:
        if geotiff_processor.geotransform is None:
            return JSONResponse({
                "success": False,
                "message": "请先上传并分割 GeoTIFF 文件"
            }, status_code=400)
        
        if last_segment_result["masks"] is None:
            return JSONResponse({
                "success": False,
                "message": "没有可用的分割结果，请先进行分割"
            }, status_code=400)
        
        data = await request.json()
        use_pipeline = data.get("use_pipeline", True)
        simplify_tolerance = data.get("simplify_tolerance", None)
        processing_preset = data.get("processing_preset", "default")
        processing_config = data.get("processing_config", {})
        
        if use_pipeline:
            # 使用处理管道重新生成
            geojson, pipeline_result = _process_masks_with_pipeline(
                masks=last_segment_result["masks"],
                labels=last_segment_result["labels"],
                scores=last_segment_result["scores"],
                processing_preset=processing_preset,
                processing_config=processing_config
            )
            
            response_data = {
                "success": True,
                "geojson": geojson,
                "message": "GeoJSON 已使用处理管道重新生成",
                "pipeline_used": True
            }
            
            if pipeline_result and pipeline_result.quality_report:
                response_data["quality_report"] = pipeline_result.quality_report.to_dict()
            if pipeline_result:
                response_data["processing_log"] = pipeline_result.processing_log
        else:
            # 使用原有方法重新生成
            geojson = geotiff_processor.masks_to_geojson(
                masks=last_segment_result["masks"],
                labels=last_segment_result["labels"],
                scores=last_segment_result["scores"],
                simplify_tolerance=simplify_tolerance
            )
            
            response_data = {
                "success": True,
                "geojson": geojson,
                "message": "GeoJSON 已重新生成",
                "pipeline_used": False
            }
        
        return JSONResponse(response_data)
        
    except Exception as e:
        print(f"❌ 重新生成 GeoJSON 失败: {e}")
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"重新生成失败: {str(e)}"
        }, status_code=500)


@router.get("/geotiff/processing-presets")
async def get_geotiff_processing_presets():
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
            "buildings": "建筑物提取优化，启用直角化，适合提取房屋、厂房等",
            "roads": "道路提取优化，更多平滑迭代，适合提取道路、河流等线状地物",
            "water": "水体提取优化，更大简化容差，适合提取湖泊、水库等面状水体"
        }
    })


# ==================== 分块处理核心函数（在线程池中执行） ====================
def _do_segment_geotiff_tiling(
    task_id: str,
    text_prompt: str,
    box_threshold: float,
    text_threshold: float,
    tile_size: Optional[int],
    tile_overlap: Optional[int]
):
    """
    分块处理核心逻辑（同步函数，在线程池中执行）
    """
    predictor = get_sam_predictor()
    
    def update_progress(progress: int, stage: str, message: str):
        task_manager.update_task(task_id, 
            progress=progress,
            stage=stage,
            message=message
        )
    
    try:
        task_manager.update_task(task_id, status="running", progress=0, stage="初始化", message="正在准备分块处理...")
        
        # 确保模型已加载
        if not predictor.is_loaded:
            update_progress(2, "初始化", "正在加载模型...")
            predictor.load_model(device=config.MODEL_DEVICE, version="sam3")
        
        print(f"🔄 开始两阶段分块处理: {text_prompt}")
        
        import rasterio
        from rasterio.windows import Window
        
        file_path = geotiff_processor.current_file
        original_shape = (geotiff_processor.image_shape[0], geotiff_processor.image_shape[1])
        
        if geotiff_processor.original_shape:
            original_shape = geotiff_processor.original_shape
        
        # 计算预览缩放比例
        preview_scale = geotiff_processor._calculate_downsample_factor(
            original_shape[1], original_shape[0]
        )
        
        # ============ 阶段1: 分块检测，收集所有候选框 ============
        update_progress(5, "阶段1: 分块检测", "正在计算分块参数...")
        print("   阶段1: 分块检测...")
        
        all_candidate_boxes = []  # [{box, label, score}, ...]
        
        # 先获取图像尺寸和分辨率信息
        with rasterio.open(file_path) as src:
            width, height = src.width, src.height
            
            # 获取推荐的分块尺寸（基于分辨率）
            if geotiff_processor.recommended_tile_size:
                detection_tile_size = geotiff_processor.recommended_tile_size
                print(f"   使用推荐分块尺寸: {detection_tile_size}px (基于分辨率 {geotiff_processor.pixel_size:.4f})")
            else:
                detection_tile_size = tile_size or 1024
                print(f"   使用默认分块尺寸: {detection_tile_size}px")
        
        # 使用 50% 重叠确保目标不被切断
        detection_overlap = detection_tile_size // 2
        step = detection_tile_size - detection_overlap
        
        # 计算总分块数
        cols = (width + step - 1) // step
        rows = (height + step - 1) // step
        total_tiles = cols * rows
        
        print(f"   分块参数: {detection_tile_size}px, 重叠: {detection_overlap}px, 步长: {step}px")
        print(f"   预计分块数: {total_tiles} ({cols}列 x {rows}行)")
        
        tile_count = 0
        
        with rasterio.open(file_path) as src:
            row = 0
            y = 0
            while y < height:
                col = 0
                x = 0
                while x < width:
                    tile_w = min(detection_tile_size, width - x)
                    tile_h = min(detection_tile_size, height - y)
                    
                    # 读取分块
                    window = Window(x, y, tile_w, tile_h)
                    tile_data = src.read(window=window)
                    tile_rgb = geotiff_processor._bands_to_rgb(tile_data)
                    
                    tile_count += 1
                    
                    # 更新进度
                    tile_progress = 5 + int((tile_count / total_tiles) * 40)  # 5-45%
                    update_progress(tile_progress, "阶段1: 分块检测", f"检测分块 {tile_count}/{total_tiles}")
                    
                    print(f"     分块 {tile_count}/{total_tiles}: ({col},{row}) {tile_w}x{tile_h}")
                    
                    # 检测
                    predictor.set_image(tile_rgb)
                    result = predictor.predict_text(
                        text_prompt=text_prompt,
                        box_threshold=box_threshold,
                        text_threshold=text_threshold
                    )
                    
                    if result.get("boxes"):
                        for i, box in enumerate(result["boxes"]):
                            # 转换为原图坐标
                            orig_box = [
                                x + box[0],
                                y + box[1],
                                x + box[2],
                                y + box[3]
                            ]
                            label = result["labels"][i] if i < len(result.get("labels", [])) else text_prompt
                            score = result["scores"][i] if i < len(result.get("scores", [])) else 1.0
                            all_candidate_boxes.append({
                                "box": orig_box,
                                "label": label,
                                "score": score
                            })
                    
                    x += step
                    col += 1
                    if x >= width:
                        break
                
                y += step
                row += 1
                if y >= height:
                    break
        
        print(f"   收集到 {len(all_candidate_boxes)} 个候选框")
        
        if not all_candidate_boxes:
            task_manager.update_task(task_id,
                status="completed",
                progress=100,
                stage="完成",
                message=f"未检测到 '{text_prompt}'",
                result={
                    "success": False,
                    "message": f"未检测到 '{text_prompt}'",
                    "count": 0
                }
            )
            return
        
        # ============ NMS 去重 ============
        def calculate_iou(box1, box2):
            x1 = max(box1[0], box2[0])
            y1 = max(box1[1], box2[1])
            x2 = min(box1[2], box2[2])
            y2 = min(box1[3], box2[3])
            
            inter_area = max(0, x2 - x1) * max(0, y2 - y1)
            box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
            box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
            
            union_area = box1_area + box2_area - inter_area
            return inter_area / union_area if union_area > 0 else 0
        
        def nms(candidates, iou_threshold=0.5):
            if not candidates:
                return []
            sorted_candidates = sorted(candidates, key=lambda x: x["score"], reverse=True)
            keep = []
            while sorted_candidates:
                best = sorted_candidates.pop(0)
                keep.append(best)
                sorted_candidates = [
                    c for c in sorted_candidates
                    if calculate_iou(best["box"], c["box"]) < iou_threshold
                ]
            return keep
        
        update_progress(48, "NMS去重", f"正在去除重复检测框...")
        
        unique_boxes = nms(all_candidate_boxes, iou_threshold=0.5)
        print(f"   NMS 后保留 {len(unique_boxes)} 个目标")
        
        update_progress(50, "NMS去重", f"去重完成，发现 {len(unique_boxes)} 个目标")
        
        # ============ 阶段2: 精细分割 ============
        print("   阶段2: 精细分割...")
        
        all_tile_results = []
        expand_ratio = 0.2
        
        with rasterio.open(file_path) as src:
            for i, item in enumerate(unique_boxes):
                # 更新进度
                target_progress = 50 + int(((i + 1) / len(unique_boxes)) * 40)  # 50-90%
                update_progress(target_progress, "阶段2: 精细分割", f"精细分割 {i + 1}/{len(unique_boxes)}")
                
                box = item["box"]
                
                # 扩展框
                box_w = box[2] - box[0]
                box_h = box[3] - box[1]
                expand_w = int(box_w * expand_ratio)
                expand_h = int(box_h * expand_ratio)
                
                x1 = max(0, int(box[0]) - expand_w)
                y1 = max(0, int(box[1]) - expand_h)
                x2 = min(width, int(box[2]) + expand_w)
                y2 = min(height, int(box[3]) + expand_h)
                
                region_w = x2 - x1
                region_h = y2 - y1
                
                # 限制最大区域
                max_region = 2048
                if region_w > max_region or region_h > max_region:
                    scale = max_region / max(region_w, region_h)
                    new_w = int(region_w * scale)
                    new_h = int(region_h * scale)
                    
                    window = Window(x1, y1, region_w, region_h)
                    region_data = src.read(window=window)
                    region_rgb = geotiff_processor._bands_to_rgb(region_data)
                    
                    region_img = Image.fromarray(region_rgb)
                    region_img = region_img.resize((new_w, new_h), Image.BILINEAR)
                    region_rgb = np.array(region_img)
                    
                    region_scale = region_w / new_w
                else:
                    window = Window(x1, y1, region_w, region_h)
                    region_data = src.read(window=window)
                    region_rgb = geotiff_processor._bands_to_rgb(region_data)
                    region_scale = 1.0
                
                print(f"     精细分割 {i+1}/{len(unique_boxes)}: {region_w}x{region_h}")
                
                # 使用框提示进行分割
                predictor.set_image(region_rgb)
                
                orig_box = item["box"]
                
                if region_scale > 1:
                    rel_x1 = (orig_box[0] - x1) / region_scale
                    rel_y1 = (orig_box[1] - y1) / region_scale
                    rel_x2 = (orig_box[2] - x1) / region_scale
                    rel_y2 = (orig_box[3] - y1) / region_scale
                    current_h, current_w = region_rgb.shape[:2]
                else:
                    rel_x1 = orig_box[0] - x1
                    rel_y1 = orig_box[1] - y1
                    rel_x2 = orig_box[2] - x1
                    rel_y2 = orig_box[3] - y1
                    current_h, current_w = region_h, region_w
                
                rel_x1 = max(0, min(rel_x1, current_w - 1))
                rel_y1 = max(0, min(rel_y1, current_h - 1))
                rel_x2 = max(rel_x1 + 1, min(rel_x2, current_w))
                rel_y2 = max(rel_y1 + 1, min(rel_y2, current_h))
                
                # 使用框提示进行分割
                try:
                    result = predictor.predict_box(
                        box=(int(rel_x1), int(rel_y1), int(rel_x2), int(rel_y2)),
                        multimask=False
                    )
                    
                    if result.get("best_mask") is not None:
                        mask = result["best_mask"]
                        
                        if region_scale > 1:
                            mask_img = Image.fromarray((mask * 255).astype(np.uint8))
                            mask_img = mask_img.resize((region_w, region_h), Image.NEAREST)
                            mask = np.array(mask_img) > 127
                        
                        all_tile_results.append({
                            "mask": mask.astype(np.uint8),
                            "tile_x": x1,
                            "tile_y": y1,
                            "label": item["label"],
                            "score": item["score"],
                            "box": [x1, y1, x2, y2],
                            "is_refined": True
                        })
                        continue
                except Exception as e:
                    print(f"       框提示分割失败: {e}")
                
                # 框提示失败，尝试文本提示
                try:
                    result = predictor.predict_text(
                        text_prompt=text_prompt,
                        box_threshold=box_threshold,
                        text_threshold=text_threshold
                    )
                    
                    if result.get("masks") and len(result["masks"]) > 0:
                        mask = result["masks"][0]
                        
                        if region_scale > 1:
                            mask_img = Image.fromarray((mask * 255).astype(np.uint8))
                            mask_img = mask_img.resize((region_w, region_h), Image.NEAREST)
                            mask = np.array(mask_img) > 127
                        
                        all_tile_results.append({
                            "mask": mask.astype(np.uint8),
                            "tile_x": x1,
                            "tile_y": y1,
                            "label": item["label"],
                            "score": item["score"],
                            "box": [x1, y1, x2, y2],
                            "is_refined": True
                        })
                        continue
                except Exception as e:
                    print(f"       文本提示分割失败: {e}")
                
                # 都失败了，使用矩形框
                print(f"       使用备用矩形掩膜")
                simple_mask = np.zeros((region_h, region_w), dtype=np.uint8)
                inner_x1 = max(0, int(orig_box[0] - x1))
                inner_y1 = max(0, int(orig_box[1] - y1))
                inner_x2 = min(region_w, int(orig_box[2] - x1))
                inner_y2 = min(region_h, int(orig_box[3] - y1))
                simple_mask[inner_y1:inner_y2, inner_x1:inner_x2] = 1
                
                all_tile_results.append({
                    "mask": simple_mask,
                    "tile_x": x1,
                    "tile_y": y1,
                    "label": item["label"],
                    "score": item["score"],
                    "box": [x1, y1, x2, y2],
                    "is_refined": False
                })
        
        refined_count = sum(1 for item in all_tile_results if item.get("is_refined", False))
        fallback_count = len(all_tile_results) - refined_count
        
        # ============ 生成 GeoJSON ============
        update_progress(92, "生成结果", "正在生成 GeoJSON...")
        
        print(f"🔗 两阶段处理完成: 总计 {len(all_tile_results)} 个目标 (精细分割: {refined_count}, 备用矩形: {fallback_count})")
        
        all_labels = [item["label"] for item in all_tile_results]
        all_scores = [item["score"] for item in all_tile_results]
        
        response_data = {
            "success": True,
            "text": text_prompt,
            "count": len(all_tile_results),
            "processing_mode": "tiling",
            "tiles_processed": tile_count,
            "candidates_before_nms": len(all_candidate_boxes),
            "candidates_after_nms": len(unique_boxes),
            "refined_count": refined_count,
            "fallback_count": fallback_count
        }
        
        # 生成 GeoJSON
        if geotiff_processor.geotransform is not None:
            try:
                from rasterio.features import shapes
                from shapely.geometry import shape, mapping
                from shapely.ops import unary_union
                import rasterio as rio
                
                original_transform = geotiff_processor._original_transform if hasattr(
                    geotiff_processor, '_original_transform') else geotiff_processor.geotransform
                
                features = []
                for i, item in enumerate(all_tile_results):
                    mask = item["mask"]
                    tile_x, tile_y = item["tile_x"], item["tile_y"]
                    is_refined = item.get("is_refined", True)
                    
                    tile_transform = rio.Affine(
                        original_transform.a,
                        original_transform.b,
                        original_transform.c + tile_x * original_transform.a,
                        original_transform.d,
                        original_transform.e,
                        original_transform.f + tile_y * original_transform.e
                    )
                    
                    mask_binary = (mask > 0).astype(np.uint8)
                    polygons = []
                    for geom, value in shapes(mask_binary, transform=tile_transform):
                        if value == 1:
                            poly = shape(geom)
                            if poly.is_valid and poly.area > 0:
                                polygons.append(poly)
                    
                    if polygons:
                        merged = unary_union(polygons)
                        pixel_size = abs(original_transform.a)
                        merged = merged.simplify(pixel_size * 0.3, preserve_topology=True)
                        
                        geom_dict = mapping(merged)
                        if geotiff_processor.transformer:
                            geom_dict = geotiff_processor.transform_geometry_to_wgs84(geom_dict)
                        
                        feature = {
                            "type": "Feature",
                            "properties": {
                                "id": i,
                                "label": item["label"],
                                "score": round(item["score"], 4),
                                "confidence": round(item["score"], 4),
                                "refined": is_refined
                            },
                            "geometry": geom_dict
                        }
                        features.append(feature)
                
                geojson = {
                    "type": "FeatureCollection",
                    "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
                    "features": features
                }
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                geojson_filename = f"segment_{text_prompt}_tiling_{timestamp}.geojson"
                geojson_path = config.GEOJSON_DIR / geojson_filename
                geotiff_processor.save_geojson(geojson, str(geojson_path))
                
                response_data["geojson"] = geojson
                response_data["geojson_file"] = str(geojson_path)
                response_data["has_geo_coords"] = True
                
            except Exception as e:
                print(f"⚠️ GeoJSON 生成失败: {e}")
                import traceback
                traceback.print_exc()
                response_data["has_geo_coords"] = False
        else:
            response_data["has_geo_coords"] = False
        
        # 生成响应数据
        update_progress(95, "生成响应", "正在生成响应数据...")
        print("📤 生成响应数据...")
        
        scaled_boxes = []
        for item in all_tile_results:
            box = item["box"]
            is_preview = item.get("is_preview", False)
            
            if is_preview:
                scaled_box = [box[0], box[1], box[2], box[3]]
            else:
                scaled_box = [
                    box[0] / preview_scale,
                    box[1] / preview_scale,
                    box[2] / preview_scale,
                    box[3] / preview_scale
                ]
            scaled_boxes.append(scaled_box)
        
        print(f"   - 处理 {len(scaled_boxes)} 个检测框")
        
        # 生成合并掩膜用于预览显示
        print("   - 生成合并掩膜...")
        preview_h, preview_w = geotiff_processor.image_shape[:2]
        combined_mask = np.zeros((preview_h, preview_w), dtype=np.uint8)
        
        for item in all_tile_results:
            mask = item["mask"]
            tile_x, tile_y = item["tile_x"], item["tile_y"]
            mask_h, mask_w = mask.shape[:2]
            
            # 缩放掩膜到预览尺寸
            scaled_tile_x = int(tile_x / preview_scale)
            scaled_tile_y = int(tile_y / preview_scale)
            scaled_mask_w = int(mask_w / preview_scale)
            scaled_mask_h = int(mask_h / preview_scale)
            
            if scaled_mask_w > 0 and scaled_mask_h > 0:
                from PIL import Image as PILImage
                mask_img = PILImage.fromarray((mask > 0).astype(np.uint8) * 255)
                mask_resized = np.array(mask_img.resize((scaled_mask_w, scaled_mask_h), PILImage.NEAREST))
                
                # 计算有效区域
                end_y = min(scaled_tile_y + scaled_mask_h, preview_h)
                end_x = min(scaled_tile_x + scaled_mask_w, preview_w)
                valid_h = end_y - scaled_tile_y
                valid_w = end_x - scaled_tile_x
                
                if valid_h > 0 and valid_w > 0:
                    combined_mask[scaled_tile_y:end_y, scaled_tile_x:end_x] = np.maximum(
                        combined_mask[scaled_tile_y:end_y, scaled_tile_x:end_x],
                        mask_resized[:valid_h, :valid_w]
                    )
        
        # 转换为带颜色的 RGBA 掩膜
        colored_mask = np.zeros((preview_h, preview_w, 4), dtype=np.uint8)
        mask_color = [139, 92, 246]  # 紫色
        colored_mask[combined_mask > 0] = [mask_color[0], mask_color[1], mask_color[2], 180]
        
        # 编码为 base64
        import io
        import base64
        from PIL import Image as PILImage
        mask_pil = PILImage.fromarray(colored_mask, mode='RGBA')
        buffer = io.BytesIO()
        mask_pil.save(buffer, format='PNG', optimize=True)
        combined_mask_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        print(f"   - 合并掩膜尺寸: {preview_w}x{preview_h}")
        
        masks_preview = [{"score": item["score"]} for item in all_tile_results]
        
        response_data["masks"] = masks_preview
        response_data["combined_mask"] = combined_mask_base64  # 添加合并掩膜
        response_data["boxes"] = scaled_boxes
        response_data["labels"] = all_labels
        response_data["scores"] = all_scores
        response_data["categories"] = list(set(all_labels))
        
        print(f"✓ 两阶段分块处理完成，返回 {len(scaled_boxes)} 个目标 (NMS前: {len(all_candidate_boxes)}, NMS后: {len(unique_boxes)})")
        
        # 更新全局 last_segment_result 以便规整化使用
        global last_segment_result
        # 将每个目标的掩膜转换为布尔数组保存
        mask_list = [item["mask"] > 0 for item in all_tile_results]
        last_segment_result = {
            "masks": mask_list,
            "labels": all_labels,
            "scores": all_scores,
            "tile_results": all_tile_results  # 保存完整的分块结果用于其他处理
        }
        print(f"📦 已更新 last_segment_result，共 {len(mask_list)} 个掩膜")
        
        # 标记任务完成
        task_manager.update_task(task_id,
            status="completed",
            progress=100,
            stage="完成",
            message=f"处理完成，检测到 {len(scaled_boxes)} 个目标",
            result=response_data
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        
        task_manager.update_task(task_id,
            status="failed",
            progress=0,
            stage="错误",
            message=f"处理失败: {str(e)}",
            error=str(e)
        )


@router.post("/sam_demo/segment_geotiff_tiling")
async def sam_demo_segment_geotiff_tiling(request: Request):
    """
    使用分块处理对大型 GeoTIFF 进行高精度分割（异步任务模式）
    
    请求体:
    {
        "text": "建筑物",
        "box_threshold": 0.25,
        "text_threshold": 0.25,
        "tile_size": 1024,
        "tile_overlap": 128
    }
    
    返回:
    {
        "success": true,
        "task_id": "abc12345",
        "message": "任务已提交"
    }
    """
    if not GEOTIFF_AVAILABLE:
        return JSONResponse({
            "success": False,
            "message": "GeoTIFF 支持不可用"
        }, status_code=500)
    
    try:
        if geotiff_processor.current_file is None:
            return JSONResponse({
                "success": False,
                "message": "请先上传 GeoTIFF 文件"
            }, status_code=400)
        
        data = await request.json()
        text_prompt = data.get("text", "")
        box_threshold = data.get("box_threshold", 0.25)
        text_threshold = data.get("text_threshold", 0.25)
        tile_size = data.get("tile_size")
        tile_overlap = data.get("tile_overlap")
        
        if not text_prompt:
            return JSONResponse({
                "success": False,
                "message": "请提供 text 参数"
            }, status_code=400)
        
        # 创建任务
        task_id = task_manager.create_task()
        print(f"✅ 提交任务成功: {task_id}")
        
        # 在线程池中执行处理任务
        _executor.submit(
            _do_segment_geotiff_tiling,
            task_id,
            text_prompt,
            box_threshold,
            text_threshold,
            tile_size,
            tile_overlap
        )
        
        # 立即返回任务 ID
        return JSONResponse({
            "success": True,
            "task_id": task_id,
            "message": "任务已提交，正在后台处理"
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"提交任务失败: {str(e)}"
        }, status_code=500)


# 导出路由
geotiff_router = router
