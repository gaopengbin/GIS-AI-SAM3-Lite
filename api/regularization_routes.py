# -*- coding: utf-8 -*-
"""
规整化 API 路由

提供建筑物规整化相关的 API 接口
"""

import traceback
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

import config

# 创建路由器
regularization_router = APIRouter(prefix="/api/regularization", tags=["regularization"])

# 尝试导入规整化模块
try:
    from modules.regularization import load_model as load_regularization_model, regularization
    REGULARIZATION_AVAILABLE = True
except ImportError as e:
    REGULARIZATION_AVAILABLE = False
    print(f"⚠️ 规整化模块不可用: {e}")

# 模型缓存
_regularization_model = None
_regularization_device = None


def _get_regularization_model():
    """获取或加载规整化模型"""
    global _regularization_model, _regularization_device
    
    if _regularization_model is not None:
        return _regularization_model, _regularization_device
    
    if not REGULARIZATION_AVAILABLE:
        raise RuntimeError("规整化模块不可用")
    
    _regularization_model, _regularization_device = load_regularization_model(
        encoder_path=str(config.REGULARIZATION_ENCODER),
        generator_path=str(config.REGULARIZATION_GENERATOR),
        device=config.MODEL_DEVICE
    )
    
    return _regularization_model, _regularization_device


@regularization_router.get("/status")
async def get_regularization_status():
    """获取规整化模块状态"""
    global _regularization_model
    
    model_loaded = _regularization_model is not None
    
    # 检查模型文件是否存在
    encoder_exists = config.REGULARIZATION_ENCODER.exists()
    generator_exists = config.REGULARIZATION_GENERATOR.exists()
    
    return JSONResponse({
        "available": REGULARIZATION_AVAILABLE,
        "model_loaded": model_loaded,
        "encoder_exists": encoder_exists,
        "generator_exists": generator_exists,
        "encoder_path": str(config.REGULARIZATION_ENCODER),
        "generator_path": str(config.REGULARIZATION_GENERATOR),
        "batch_size": config.REGULARIZATION_BATCH_SIZE,
        "device": config.MODEL_DEVICE
    })


@regularization_router.post("/load_model")
async def load_regularization_model_api():
    """预加载规整化模型"""
    try:
        if not REGULARIZATION_AVAILABLE:
            return JSONResponse({
                "success": False,
                "message": "规整化模块不可用"
            }, status_code=500)
        
        model, device = _get_regularization_model()
        
        return JSONResponse({
            "success": True,
            "message": "规整化模型加载成功",
            "device": str(device)
        })
    except Exception as e:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"模型加载失败: {str(e)}"
        }, status_code=500)


@regularization_router.post("/process")
async def regularize_masks(request: Request):
    """
    对分割掩膜进行建筑物规整化
    
    请求体:
    {
        "use_last_result": true,  // 使用最后一次分割结果
        // 或者直接传入掩膜数据
        "masks_base64": [...],    // base64 编码的掩膜列表
        "batch_size": 32,         // 批处理大小（可选）
        "min_size": 10            // 最小建筑物像素数（可选）
    }
    
    返回:
    {
        "success": true,
        "count": 10,
        "geojson": {...},  // 规整化后的 GeoJSON
        "masks_base64": [...] // 规整化后的掩膜（可选）
    }
    """
    # 导入 sam_routes 和 geotiff_routes 中的相关函数
    from api.sam_routes import _get_predictor
    from api import geotiff_routes  # 导入模块而非变量，确保获取最新值
    
    if not REGULARIZATION_AVAILABLE:
        return JSONResponse({
            "success": False,
            "message": "规整化模块不可用"
        }, status_code=500)
    
    try:
        import numpy as np
        from PIL import Image
        import io
        import base64
        
        data = await request.json()
        use_last_result = data.get("use_last_result", True)
        batch_size = data.get("batch_size", config.REGULARIZATION_BATCH_SIZE)
        min_size = data.get("min_size", 10)
        output_masks = data.get("output_masks", False)
        
        # 获取预测器
        predictor = _get_predictor()
        
        # 获取要规整化的掩膜
        if use_last_result:
            last_segment_result = geotiff_routes.last_segment_result
            if last_segment_result is None or last_segment_result.get("masks") is None:
                return JSONResponse({
                    "success": False,
                    "message": "没有可用的分割结果，请先进行分割"
                }, status_code=400)
            
            masks = last_segment_result["masks"]
            labels = last_segment_result.get("labels", [])
            scores = last_segment_result.get("scores", [])
            
            # 检测是否是分块处理的结果（包含 tile_results 且有位置信息）
            tile_results = last_segment_result.get("tile_results")
            is_tiling_result = tile_results is not None and len(tile_results) > 0
        else:
            # 从请求中解析掩膜
            masks_base64 = data.get("masks_base64", [])
            if not masks_base64:
                return JSONResponse({
                    "success": False,
                    "message": "请提供 masks_base64 或设置 use_last_result=true"
                }, status_code=400)
            
            masks = []
            for mask_b64 in masks_base64:
                mask_bytes = base64.b64decode(mask_b64)
                mask_img = Image.open(io.BytesIO(mask_bytes))
                masks.append(np.array(mask_img) > 127)
            
            labels = data.get("labels", ["building"] * len(masks))
            scores = data.get("scores", [1.0] * len(masks))
            is_tiling_result = False
        
        # 对于分块处理结果，使用特殊的逐个处理逻辑
        if use_last_result and is_tiling_result:
            print(f"🔄 检测到分块处理结果，将对 {len(tile_results)} 个建筑物逐个进行规整化...")
            
            # 加载规整化模型
            model, device = _get_regularization_model()
            
            # 对每个建筑物单独进行规整化
            regularized_results = []
            total = len(tile_results)
            
            for idx, item in enumerate(tile_results):
                try:
                    mask = item["mask"]
                    tile_x = item["tile_x"]
                    tile_y = item["tile_y"]
                    label = item.get("label", "building")
                    score = item.get("score", 1.0)
                    
                    if idx % 100 == 0:
                        print(f"  规整化进度: {idx+1}/{total}")
                    
                    # 创建该建筑物区域的 RGB 补丁（使用灰度填充，因为规整化主要看形状）
                    mask_h, mask_w = mask.shape[:2]
                    # 创建一个简单的灰度图作为 RGB 输入
                    rgb_patch = np.ones((mask_h, mask_w, 3), dtype=np.uint8) * 128
                    
                    # 将掩膜转换为 uint8 格式
                    mask_uint8 = (mask > 0).astype(np.uint8) * 255
                    
                    # 进行规整化
                    regularized_mask = regularization(
                        rgb=rgb_patch,
                        ins_segmentation=mask_uint8,
                        model=model,
                        device=device,
                        in_mode="semantic",
                        out_mode="semantic",
                        min_size=min_size,
                        batch_size=1,
                        progress_callback=None
                    )
                    
                    regularized_results.append({
                        "mask": regularized_mask,
                        "tile_x": tile_x,
                        "tile_y": tile_y,
                        "label": label,
                        "score": score
                    })
                except Exception as e:
                    print(f"  ⚠️ 规整化建筑物 {idx+1} 失败: {e}")
                    # 保留原始掩膜
                    regularized_results.append(item)
            
            print(f"✅ 分块规整化完成，共处理 {len(regularized_results)} 个建筑物")
            
            # 从规整化后的掩膜提取多边形
            import cv2
            
            # 获取 GeoTIFF 处理器进行坐标转换
            geotiff_processor = geotiff_routes.geotiff_processor
            
            # 获取原始变换
            transform = None
            if geotiff_processor and geotiff_processor.geotransform is not None:
                try:
                    from rasterio.transform import Affine
                    if hasattr(geotiff_processor, '_original_transform'):
                        transform = geotiff_processor._original_transform
                    elif hasattr(geotiff_processor.geotransform, 'a'):
                        transform = geotiff_processor.geotransform
                except ImportError:
                    pass
            
            # 构建 GeoJSON
            geojson = {
                "type": "FeatureCollection",
                "features": []
            }
            
            for idx, item in enumerate(regularized_results):
                mask = item["mask"]
                tile_x = item["tile_x"]
                tile_y = item["tile_y"]
                label = item.get("label", "building")
                score = item.get("score", 1.0)
                
                # 从掩膜提取轮廓
                mask_uint8 = (mask > 0).astype(np.uint8) * 255
                contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                for contour in contours:
                    if len(contour) >= 3:
                        epsilon = 0.002 * cv2.arcLength(contour, True)
                        approx = cv2.approxPolyDP(contour, epsilon, True)
                        
                        if len(approx) >= 3:
                            # 转换为地理坐标
                            if transform is not None:
                                geo_coords = []
                                for pt in approx:
                                    # 局部坐标转原图坐标，再转地理坐标
                                    orig_x = tile_x + pt[0][0]
                                    orig_y = tile_y + pt[0][1]
                                    x_geo, y_geo = transform * (orig_x, orig_y)
                                    geo_coords.append([x_geo, y_geo])
                            else:
                                geo_coords = [[tile_x + pt[0][0], tile_y + pt[0][1]] for pt in approx]
                            
                            # 闭合多边形
                            if geo_coords[0] != geo_coords[-1]:
                                geo_coords.append(geo_coords[0])
                            
                            feature = {
                                "type": "Feature",
                                "properties": {
                                    "id": idx,
                                    "label": label,
                                    "confidence": round(score, 4),
                                    "regularized": True
                                },
                                "geometry": {
                                    "type": "Polygon",
                                    "coordinates": [geo_coords]
                                }
                            }
                            geojson["features"].append(feature)
            
            # 如果有坐标转换器，转换到 WGS84
            if geotiff_processor and geotiff_processor.transformer:
                for feature in geojson["features"]:
                    if feature.get("geometry"):
                        feature["geometry"] = geotiff_processor.transform_geometry_to_wgs84(
                            feature["geometry"]
                        )
            
            result = {
                "success": True,
                "count": len(geojson["features"]),
                "geojson": geojson,
                "message": f"成功规整化 {len(geojson['features'])} 个建筑物 (分块模式)"
            }
            
            return JSONResponse(result)
        
        # 原有的非分块处理逻辑
        
        # 获取 RGB 图像
        rgb_image = predictor._current_image
        if rgb_image is None:
            return JSONResponse({
                "success": False,
                "message": "请先上传图像"
            }, status_code=400)
        
        # 合并所有掩膜为语义分割结果
        h, w = rgb_image.shape[:2]
        combined_mask = np.zeros((h, w), dtype=np.uint8)
        for mask in masks:
            if mask.shape != (h, w):
                # 调整掩膜尺寸
                mask_img = Image.fromarray((mask * 255).astype(np.uint8))
                mask_img = mask_img.resize((w, h), Image.NEAREST)
                mask = np.array(mask_img) > 127
            combined_mask = np.maximum(combined_mask, mask.astype(np.uint8) * 255)
        
        print(f"🔄 开始规整化处理，共 {len(masks)} 个建筑物...")
        
        # 加载规整化模型
        model, device = _get_regularization_model()
        
        # 进行规整化处理 (参考 Regularize 项目)
        # regularization 返回规整化后的掩膜
        regularized_mask = regularization(
            rgb=rgb_image,
            ins_segmentation=combined_mask,
            model=model,
            device=device,
            in_mode="semantic",
            out_mode="semantic",
            min_size=min_size,
            batch_size=batch_size,
            progress_callback=lambda cur, tot: print(f"  处理进度: {cur}/{tot}")
        )
        
        # 转换为 0-255 掩膜
        regularized_mask = (regularized_mask > 0).astype(np.uint8) * 255
        
        # 从掩膜提取多边形 (参考 Regularize 项目的 mask_to_polygons)
        import cv2
        polygons = []
        contours, _ = cv2.findContours(regularized_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            if len(contour) >= 3:
                epsilon = 0.002 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)
                points = [[int(pt[0][0]), int(pt[0][1])] for pt in approx]
                if len(points) >= 3:
                    polygons.append(points)
        
        print(f"✅ 规整化完成，共提取 {len(polygons)} 个建筑物多边形")
        
        # 获取 GeoTIFF 处理器进行坐标转换
        from api.geotiff_routes import geotiff_processor
        
        # 构建 GeoJSON
        geojson = {
            "type": "FeatureCollection",
            "features": []
        }
        
        # 获取地理变换信息
        transform = None
        if geotiff_processor and geotiff_processor.geotransform is not None:
            try:
                from rasterio.transform import Affine
                gt = geotiff_processor.geotransform
                
                if geotiff_processor.is_downsampled and hasattr(geotiff_processor, '_original_transform'):
                    original_t = geotiff_processor._original_transform
                    scale = geotiff_processor.scale_factor
                    transform = Affine(
                        original_t.a * scale, original_t.b, original_t.c,
                        original_t.d, original_t.e * scale, original_t.f
                    )
                elif hasattr(gt, 'a'):
                    transform = gt
                else:
                    transform = Affine(gt[1], gt[2], gt[0], gt[4], gt[5], gt[3])
            except ImportError:
                pass
        
        for i, polygon in enumerate(polygons):
            # polygon 是像素坐标 [[x,y], [x,y], ...]
            # 需要转换为地理坐标
            if transform is not None:
                geo_coords = []
                for pt in polygon:
                    # 像素坐标 -> 地理坐标
                    x_geo, y_geo = transform * (pt[0], pt[1])
                    geo_coords.append([x_geo, y_geo])
            else:
                geo_coords = polygon.copy()
            
            # GeoJSON 要求闭合多边形
            if geo_coords[0] != geo_coords[-1]:
                geo_coords.append(geo_coords[0])
            
            feature = {
                "type": "Feature",
                "properties": {
                    "id": i,
                    "label": "building",
                    "regularized": True
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [geo_coords]
                }
            }
            geojson["features"].append(feature)
        
        # 如果有坐标转换器，转换到 WGS84
        if geotiff_processor and geotiff_processor.transformer:
            for feature in geojson["features"]:
                if feature.get("geometry"):
                    feature["geometry"] = geotiff_processor.transform_geometry_to_wgs84(
                        feature["geometry"]
                    )
        
        # 构建响应
        result = {
            "success": True,
            "count": len(polygons),
            "geojson": geojson,
            "message": f"成功规整化 {len(polygons)} 个建筑物"
        }
        
        # 可选: 返回规整化后的掩膜图像
        if output_masks:
            # 将掩膜转换为 base64
            mask_img = Image.fromarray(regularized_mask)
            buffer = io.BytesIO()
            mask_img.save(buffer, format="PNG")
            result["combined_mask"] = base64.b64encode(buffer.getvalue()).decode()
        
        return JSONResponse(result)
        
    except Exception as e:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": f"规整化处理失败: {str(e)}"
        }, status_code=500)
