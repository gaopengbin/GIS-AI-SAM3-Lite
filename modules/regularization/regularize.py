# -*- coding: utf-8 -*-
"""
建筑物轮廓规整化核心算法

功能:
- 将不规则的建筑物分割掩膜转换为几何规则的多边形
- 支持 GPU 批量处理加速
- 支持语义分割和实例分割两种输入模式

来源: projectRegularization (已适配)
"""

import os
import sys
from pathlib import Path

import numpy as np
import torch
import cv2
from tqdm import tqdm
from skimage import measure
from skimage.transform import rescale

# 导入模型定义
from .models import GeneratorResNet, Encoder

# 尝试导入配置
try:
    import config
    # 模型路径从 config 获取
    MODEL_DIR = getattr(config, 'REGULARIZATION_MODEL_DIR', None)
except ImportError:
    MODEL_DIR = None

# 默认模型路径 (相对于本模块)
if MODEL_DIR is None:
    MODEL_DIR = Path(__file__).parent / "saved_models_gan"

MODEL_ENCODER = MODEL_DIR / "E140000_e1"
MODEL_GENERATOR = MODEL_DIR / "E140000_net"


def to_categorical(y, num_classes=None, dtype='float32'):
    """将整数标签转换为 one-hot 编码"""
    y = np.array(y, dtype='int')
    input_shape = y.shape
    if input_shape and input_shape[-1] == 1 and len(input_shape) > 1:
        input_shape = tuple(input_shape[:-1])
    y = y.ravel()
    if not num_classes:
        num_classes = np.max(y) + 1
    n = y.shape[0]
    categorical = np.zeros((n, num_classes), dtype=dtype)
    categorical[np.arange(n), y] = 1
    output_shape = input_shape + (num_classes,)
    categorical = np.reshape(categorical, output_shape)
    return categorical


def predict_building(rgb, mask, model, device=None):
    """
    使用神经网络预测单个建筑物的规整化结果
    
    Args:
        rgb: RGB图像 (H, W, 3)
        mask: 建筑物掩码 (H, W)
        model: [Encoder, Generator] 模型列表
        device: 计算设备，None则自动检测
    
    Returns:
        pred: 预测的规整化掩码
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 确保 RGB 是 3 通道
    if len(rgb.shape) == 3 and rgb.shape[2] == 4:
        rgb = rgb[:, :, :3]

    mask = to_categorical(mask, 2)

    rgb = rgb[np.newaxis, :, :, :]
    mask = mask[np.newaxis, :, :, :]

    E, G = model

    # 转换为张量并移动到设备
    rgb = torch.from_numpy(rgb).float().to(device)
    mask = torch.from_numpy(mask).float().to(device)
    rgb = rgb.permute(0, 3, 1, 2)
    mask = mask.permute(0, 3, 1, 2)

    rgb = rgb / 255.0

    # GPU 推理 (禁用梯度计算以节省显存)
    with torch.no_grad():
        pred = G(E([rgb, mask]))
        pred = pred.permute(0, 2, 3, 1)

    pred = pred.cpu().numpy()
    pred = np.argmax(pred[0, :, :, :], axis=-1)
    return pred


def predict_building_batch_gpu(rgb_list, mask_list, model, device, target_size=256):
    """
    批量预测 - 全GPU版本 (预处理+推理+后处理都在GPU上)
    
    Args:
        rgb_list: RGB图像列表 [(H, W, 3), ...]
        mask_list: 建筑物掩码列表 [(H, W), ...]
        model: [Encoder, Generator] 模型列表
        device: 计算设备
        target_size: 统一的目标尺寸
    
    Returns:
        predictions: 预测结果列表
        original_sizes: 原始尺寸列表
    """
    import torch.nn.functional as F
    
    if len(rgb_list) == 0:
        return [], []
    
    E, G = model
    batch_size = len(rgb_list)
    original_sizes = []
    
    # ===== 第1步: 快速转换到GPU并resize =====
    rgb_batch = []
    mask_batch = []
    
    for rgb, mask in zip(rgb_list, mask_list):
        h, w = rgb.shape[:2]
        original_sizes.append((h, w))
        
        # 确保 RGB 是 3 通道
        if len(rgb.shape) == 3 and rgb.shape[2] == 4:
            rgb = rgb[:, :, :3]
        
        # 转换为tensor
        rgb_t = torch.from_numpy(rgb.astype(np.float32)).to(device)  # (H, W, 3)
        mask_t = torch.from_numpy(mask.astype(np.float32)).to(device)  # (H, W)
        
        # (H, W, 3) -> (1, 3, H, W)
        rgb_t = rgb_t.permute(2, 0, 1).unsqueeze(0)
        # (H, W) -> (1, 1, H, W)
        mask_t = mask_t.unsqueeze(0).unsqueeze(0)
        
        # GPU上resize
        rgb_resized = F.interpolate(rgb_t, size=(target_size, target_size), mode='bilinear', align_corners=False)
        mask_resized = F.interpolate(mask_t, size=(target_size, target_size), mode='nearest')
        
        rgb_batch.append(rgb_resized)
        mask_batch.append(mask_resized)
    
    # 拼接成batch
    rgb_batch = torch.cat(rgb_batch, dim=0)  # (B, 3, H, W)
    mask_batch = torch.cat(mask_batch, dim=0)  # (B, 1, H, W)
    
    # ===== 第2步: GPU上做categorical (one-hot) =====
    # mask: (B, 1, H, W) -> one-hot: (B, 2, H, W)
    mask_binary = (mask_batch > 0.5).float()  # (B, 1, H, W), 值为0或1
    mask_bg = 1.0 - mask_binary  # 背景通道
    mask_onehot = torch.cat([mask_bg, mask_binary], dim=1)  # (B, 2, H, W)
    
    # 归一化RGB
    rgb_batch = rgb_batch / 255.0
    
    # ===== 第3步: GPU推理 =====
    with torch.no_grad():
        pred_batch = G(E([rgb_batch, mask_onehot]))  # (B, 2, H, W)
    
    # ===== 第4步: GPU上后处理 =====
    # argmax在GPU上
    pred_classes = torch.argmax(pred_batch, dim=1)  # (B, H, W)
    
    # GPU上resize回原始尺寸
    predictions = []
    for i in range(batch_size):
        orig_h, orig_w = original_sizes[i]
        pred_i = pred_classes[i:i+1].unsqueeze(1).float()  # (1, 1, H, W)
        pred_resized = F.interpolate(pred_i, size=(orig_h, orig_w), mode='nearest')
        predictions.append(pred_resized.squeeze().cpu().numpy())
    
    # 释放中间变量显存
    del rgb_batch, mask_batch, mask_onehot, pred_batch, pred_classes
    
    return predictions, original_sizes


def predict_building_batch(rgb_list, mask_list, model, device=None, target_size=256):
    """
    批量预测多个建筑物的规整化结果 (GPU加速版)
    自动选择最优实现
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    # 使用全GPU版本
    if device.type == 'cuda':
        return predict_building_batch_gpu(rgb_list, mask_list, model, device, target_size)
    
    # CPU fallback (原始版本)
    if len(rgb_list) == 0:
        return [], []
    
    E, G = model
    batch_size = len(rgb_list)
    original_sizes = []
    
    rgb_batch = []
    mask_batch = []
    
    for rgb, mask in zip(rgb_list, mask_list):
        original_sizes.append((rgb.shape[0], rgb.shape[1]))
        
        if len(rgb.shape) == 3 and rgb.shape[2] == 4:
            rgb = rgb[:, :, :3]
        
        rgb_resized = cv2.resize(rgb.astype(np.uint8), (target_size, target_size), interpolation=cv2.INTER_LINEAR)
        mask_resized = cv2.resize(mask.astype(np.float32), (target_size, target_size), interpolation=cv2.INTER_NEAREST)
        
        mask_cat = to_categorical(mask_resized, 2)
        
        rgb_batch.append(rgb_resized.astype(np.float32))
        mask_batch.append(mask_cat)
    
    rgb_batch = np.stack(rgb_batch, axis=0)
    mask_batch = np.stack(mask_batch, axis=0)
    
    rgb_tensor = torch.from_numpy(rgb_batch).float().to(device)
    mask_tensor = torch.from_numpy(mask_batch).float().to(device)
    
    rgb_tensor = rgb_tensor.permute(0, 3, 1, 2) / 255.0
    mask_tensor = mask_tensor.permute(0, 3, 1, 2)
    
    with torch.no_grad():
        pred_batch = G(E([rgb_tensor, mask_tensor]))
        pred_batch = pred_batch.permute(0, 2, 3, 1)
    
    pred_batch = pred_batch.cpu().numpy()
    
    predictions = []
    for i in range(batch_size):
        pred = np.argmax(pred_batch[i], axis=-1)
        orig_h, orig_w = original_sizes[i]
        pred_resized = cv2.resize(pred.astype(np.float32), (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)
        predictions.append(pred_resized)
    
    return predictions, original_sizes


def fix_limits(i_min, i_max, j_min, j_max, min_image_size=256):
    """调整边界，确保图像尺寸满足最小要求"""
    def closest_divisible_size(size, factor=4):
        while size % factor:
            size += 1
        return size

    height = i_max - i_min
    width = j_max - j_min

    # 填充行
    if height < min_image_size:
        diff = min_image_size - height
    else:
        diff = closest_divisible_size(height) - height + 16

    i_min -= (diff // 2)
    i_max += (diff // 2 + diff % 2)

    # 填充列
    if width < min_image_size:
        diff = min_image_size - width
    else:
        diff = closest_divisible_size(width) - width + 16

    j_min -= (diff // 2)
    j_max += (diff // 2 + diff % 2)

    return i_min, i_max, j_min, j_max


def regularization(rgb, ins_segmentation, model, device=None, in_mode="instance", out_mode="instance", min_size=10, batch_size=32, progress_callback=None):
    """
    对分割结果进行建筑物规整化 (批量处理加速版)
    
    Args:
        rgb: RGB卫星图像 (H, W, 3)
        ins_segmentation: 实例/语义分割结果
        model: [Encoder, Generator] 模型
        device: 计算设备
        in_mode: 输入模式 "instance" 或 "semantic"
        out_mode: 输出模式 "instance" 或 "semantic"  
        min_size: 最小建筑物像素数
        batch_size: 批处理大小 (根据GPU显存调整)
        progress_callback: 进度回调函数 progress_callback(current, total)
        
    Returns:
        regularization_result: 规整化后的掩膜
    """
    assert in_mode == "instance" or in_mode == "semantic"
    assert out_mode == "instance" or out_mode == "semantic"
    
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    if in_mode == "semantic":
        ins_segmentation = np.uint16(measure.label(ins_segmentation, background=0))

    max_instance = np.amax(ins_segmentation)
    border = 256

    ins_segmentation = np.uint16(cv2.copyMakeBorder(ins_segmentation, border, border, border, border, cv2.BORDER_CONSTANT, value=0))
    rgb = np.uint8(cv2.copyMakeBorder(rgb, border, border, border, border, cv2.BORDER_CONSTANT, value=(0, 0, 0)))

    regularization_result = np.zeros(ins_segmentation.shape, dtype=np.uint16)

    # ========== 第一阶段：快速收集建筑物信息 (优化版) ==========
    print(f"[INFO] 正在收集 {max_instance} 个建筑物信息...")
    
    # 使用 regionprops 一次性获取所有建筑物信息
    from skimage.measure import regionprops
    
    regions = regionprops(ins_segmentation)
    buildings_info = []
    
    for region in regions:
        if region.area > min_size:
            # regionprops 的 bbox 格式是 (min_row, min_col, max_row, max_col)
            i_min, j_min, i_max, j_max = region.bbox
            i_min, i_max, j_min, j_max = fix_limits(i_min, i_max, j_min, j_max)
            
            buildings_info.append({
                'ins': region.label,
                'bbox': (i_min, i_max, j_min, j_max),
                'size': region.area
            })
    
    print(f"[INFO] 有效建筑物: {len(buildings_info)} 个")
    
    # ========== 第二阶段：按尺寸分组批量处理 ==========
    small_buildings = []  # < 256x256
    medium_buildings = []  # 256-512
    large_buildings = []  # > 512 (单独处理)
    
    for info in buildings_info:
        i_min, i_max, j_min, j_max = info['bbox']
        h, w = i_max - i_min, j_max - j_min
        max_dim = max(h, w)
        
        if max_dim <= 256:
            small_buildings.append(info)
        elif max_dim <= 512:
            medium_buildings.append(info)
        else:
            large_buildings.append(info)
    
    print(f"[INFO] 小型建筑: {len(small_buildings)}, 中型: {len(medium_buildings)}, 大型: {len(large_buildings)}")
    
    # 总建筑物数量（用于进度计算）
    total_buildings = len(small_buildings) + len(medium_buildings) + len(large_buildings)
    processed_count = [0]  # 使用列表以便在嵌套函数中修改
    
    def process_batch_gpu(building_batch, target_size, desc):
        """处理一批建筑物 - GPU优化版"""
        nonlocal regularization_result
        
        if len(building_batch) == 0:
            return
        
        for batch_start in tqdm(range(0, len(building_batch), batch_size), desc=desc):
            batch_end = min(batch_start + batch_size, len(building_batch))
            current_batch = building_batch[batch_start:batch_end]
            
            rgb_list = []
            mask_list = []
            bbox_list = []
            ins_list = []
            
            for info in current_batch:
                i_min, i_max, j_min, j_max = info['bbox']
                ins = info['ins']
                
                # CPU上切片，只在推理时使用GPU
                mask = (ins_segmentation[i_min:i_max, j_min:j_max] == ins).astype(np.float32)
                rgb_mask = rgb[i_min:i_max, j_min:j_max, :3].copy()
                
                rgb_list.append(rgb_mask)
                mask_list.append(mask)
                bbox_list.append(info['bbox'])
                ins_list.append(ins)
            
            # 批量预测 (全GPU)
            predictions, _ = predict_building_batch(rgb_list, mask_list, model, device, target_size)
            
            # 写回结果
            for pred, bbox, ins in zip(predictions, bbox_list, ins_list):
                i_min, i_max, j_min, j_max = bbox
                pred_indices = np.argwhere(pred != 0)
                
                if pred_indices.shape[0] > 0:
                    pred_indices[:, 0] = pred_indices[:, 0] + i_min
                    pred_indices[:, 1] = pred_indices[:, 1] + j_min
                    x, y = pred_indices[:, 0], pred_indices[:, 1]
                    if out_mode == "semantic":
                        regularization_result[x, y] = 1
                    else:
                        regularization_result[x, y] = ins
            
            # 清理本批次的临时变量和GPU缓存
            del rgb_list, mask_list, predictions
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            # 更新进度
            processed_count[0] += len(current_batch)
            if progress_callback and total_buildings > 0:
                progress_callback(processed_count[0], total_buildings)
    
    # 处理各组建筑物
    process_batch_gpu(small_buildings, 256, "小型建筑 (GPU批量)")
    process_batch_gpu(medium_buildings, 512, "中型建筑 (GPU批量)")
    
    # 大型建筑单独处理 (避免显存溢出)
    for info in tqdm(large_buildings, desc="大型建筑 (单独)"):
        i_min, i_max, j_min, j_max = info['bbox']
        ins = info['ins']
        
        mask = np.copy(ins_segmentation[i_min:i_max, j_min:j_max] == ins)
        rgb_mask = np.copy(rgb[i_min:i_max, j_min:j_max, :3])
        
        max_building_size = 1024
        rescaled = False
        f = 1.0
        
        if mask.shape[0] > max_building_size and mask.shape[0] >= mask.shape[1]:
            f = max_building_size / mask.shape[0]
            mask = rescale(mask, f, anti_aliasing=False, preserve_range=True)
            rgb_mask = rescale(rgb_mask, f, anti_aliasing=False, preserve_range=True, channel_axis=2)
            rescaled = True
        elif mask.shape[1] > max_building_size and mask.shape[1] >= mask.shape[0]:
            f = max_building_size / mask.shape[1]
            mask = rescale(mask, f, anti_aliasing=False, preserve_range=True)
            rgb_mask = rescale(rgb_mask, f, anti_aliasing=False, preserve_range=True, channel_axis=2)
            rescaled = True
        
        rgb_mask = np.uint8(rgb_mask)
        pred = predict_building(rgb_mask, mask, model, device=device)
        
        if rescaled:
            pred = rescale(pred, 1/f, anti_aliasing=False, preserve_range=True)
        
        pred_indices = np.argwhere(pred != 0)
        if pred_indices.shape[0] > 0:
            pred_indices[:, 0] = pred_indices[:, 0] + i_min
            pred_indices[:, 1] = pred_indices[:, 1] + j_min
            x, y = pred_indices[:, 0], pred_indices[:, 1]
            if out_mode == "semantic":
                regularization_result[x, y] = 1
            else:
                regularization_result[x, y] = ins
        
        # 清理大型建筑物的临时变量和GPU缓存
        del mask, rgb_mask, pred
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        # 更新大型建筑物的进度
        processed_count[0] += 1
        if progress_callback and total_buildings > 0:
            progress_callback(processed_count[0], total_buildings)

    # 清理 GPU 显存
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return regularization_result[border:-border, border:-border]


def load_model(device=None, encoder_path=None, generator_path=None):
    """
    加载规整化模型到指定设备（GPU/CPU）
    
    Args:
        device: 计算设备，None 则自动检测
        encoder_path: Encoder 模型路径，None 使用默认路径
        generator_path: Generator 模型路径，None 使用默认路径
    
    Returns:
        (model, device): model 是 [Encoder, Generator] 列表
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    if isinstance(device, str):
        device = torch.device(device)
    
    print(f"[Regularization] 使用设备: {device}")
    if device.type == 'cuda':
        print(f"[Regularization] GPU: {torch.cuda.get_device_name(0)}")
        print(f"[Regularization] GPU 显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    
    # 使用默认路径或指定路径
    encoder_path = Path(encoder_path) if encoder_path else MODEL_ENCODER
    generator_path = Path(generator_path) if generator_path else MODEL_GENERATOR
    
    # 检查模型文件是否存在
    if not encoder_path.exists():
        raise FileNotFoundError(f"Encoder 模型不存在: {encoder_path}")
    if not generator_path.exists():
        raise FileNotFoundError(f"Generator 模型不存在: {generator_path}")
    
    E1 = Encoder()
    G = GeneratorResNet()
    
    G.load_state_dict(torch.load(generator_path, map_location=device, weights_only=True))
    E1.load_state_dict(torch.load(encoder_path, map_location=device, weights_only=True))
    E1 = E1.to(device)
    G = G.to(device)
    
    # 设置为评估模式
    E1.eval()
    G.eval()
    
    print(f"[Regularization] 模型加载完成")
    
    return [E1, G], device


def compute_IoU(mask, pred):
    """计算 IoU (交并比)"""
    mask = mask != 0
    pred = pred != 0
    
    m1 = np.logical_and(mask, pred)
    m5 = np.logical_or(mask, pred)
    
    tp = np.count_nonzero(m1)
    union = np.count_nonzero(m5)
    
    IoU = tp / (union + 1e-8) 
    return IoU
