# -*- coding: utf-8 -*-
"""
SAM 2.1 交互式演示模块

支持:
- 点击分割 (Point Prompt)
- 框选分割 (Box Prompt)
- 多点正负提示
- 文本提示分割 (Text Prompt) - 使用 Grounding DINO
- 自动分割 (Everything Mode)
- 实时预览
"""

import torch
import numpy as np
from PIL import Image
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import io
import base64
import re


# ==================== 轻量级中文翻译 ====================
def contains_chinese(text: str) -> bool:
    """检测文本是否包含中文"""
    return bool(re.search(r'[\u4e00-\u9fff]', text))


def translate_to_english(text: str) -> str:
    """
    将中文翻译为英文 (用于 SAM 3 文本提示)
    使用 translators 库调用免费翻译 API
    """
    if not contains_chinese(text):
        return text
    
    try:
        import translators as ts
        # 使用 bing 翻译，免费且稳定
        result = ts.translate_text(text, from_language='zh', to_language='en', translator='bing')
        print(f"   🌐 翻译: '{text}' → '{result}'")
        return result
    except Exception as e:
        print(f"   ⚠️ 翻译失败: {e}")
        # 返回常见中文词汇的映射
        common_map = {
            '建筑物': 'building', '建筑': 'building', '房屋': 'house', '楼房': 'building',
            '道路': 'road', '公路': 'highway', '街道': 'street', '马路': 'road',
            '车辆': 'vehicle', '汽车': 'car', '卡车': 'truck', '轿车': 'car',
            '水体': 'water', '河流': 'river', '湖泊': 'lake', '水': 'water',
            '植被': 'vegetation', '树木': 'tree', '森林': 'forest', '草地': 'grass',
            '农田': 'farmland', '田地': 'field', '耕地': 'cropland',
            '桥梁': 'bridge', '桥': 'bridge',
            '船舶': 'ship', '船': 'boat', '轮船': 'ship',
            '飞机': 'airplane', '飞机场': 'airport',
            '人': 'person', '行人': 'pedestrian',
            '猫': 'cat', '狗': 'dog', '动物': 'animal',
        }
        # 尝试匹配
        for cn, en in common_map.items():
            if cn in text:
                text = text.replace(cn, en)
        return text


class SAM2Demo:
    """
    SAM 2.1/SAM 3 交互式演示类
    
    使用方式:
        demo = SAM2Demo(model_version="sam2")  # 或 "sam3"
        demo.load_model()
        demo.set_image(image_array)
        masks = demo.predict_point(x, y, label=1)
        masks = demo.predict_box(x1, y1, x2, y2)
        masks = demo.predict_text("cat")  # 文本提示
        masks = demo.predict_everything()  # 自动分割
    """
    
    def __init__(self, device: str = "cuda", model_version: str = "sam2"):
        self.device = device
        self.model_version = model_version  # "sam2" or "sam3"
        self.predictor = None
        self.model_loaded = False
        self.current_image = None
        self.image_embedding = None
        
        # SAM 3 专用
        self.sam3_model = None           # Sam3Model - 文本分割
        self.sam3_processor = None       # Sam3Processor
        self.sam3_tracker_model = None   # Sam3TrackerModel - 点击/框选
        self.sam3_tracker_processor = None  # Sam3TrackerProcessor
        
        # Grounding DINO for text prompts (仅用于 SAM 2)
        self.grounding_model = None
        self.grounding_processor = None
        self.text_model_loaded = False
        
        # SAM 自动分割器
        self.auto_mask_generator = None
        
        # 存储最后的分割结果（用于矢量化处理）
        self._last_masks = None
        self._last_best_mask = None
        self._last_best_score = None
        self._last_labels = None
        
    def load_model(self) -> bool:
        """加载 SAM 模型 (支持 SAM 2.1 或 SAM 3)"""
        try:
            if self.model_version == "sam3":
                return self._load_sam3()
            else:
                return self._load_sam2()
        except Exception as e:
            print(f"❌ 模型加载失败: {e}")
            return False
    
    def _load_sam3(self) -> bool:
        """加载 SAM 3 模型 from ModelScope"""
        try:
            print("🚀 正在加载 SAM 3 演示模型...")
            import os
            
            checkpoint_path = None
            
            # 检查多个可能的缓存路径
            possible_paths = [
                # 当前项目的缓存
                os.path.join(os.path.dirname(__file__), '..', 'models_cache', 'facebook', 'sam3', 'sam3.pt'),
                # 原项目 GeoAIGIS 的缓存
                os.path.join(os.path.dirname(__file__), '..', '..', 'GeoAIGIS', 'models_cache', 'facebook', 'sam3', 'sam3.pt'),
                # 相对于工作目录的路径
                os.path.join('models_cache', 'facebook', 'sam3', 'sam3.pt'),
                # 绝对路径 - GeoAIGIS
                r'G:\code\GIS-AI\GeoAIGIS\models_cache\facebook\sam3\sam3.pt',
            ]
            
            for path in possible_paths:
                abs_path = os.path.abspath(path)
                if os.path.exists(abs_path):
                    checkpoint_path = abs_path
                    print(f"   ✓ 找到模型缓存: {checkpoint_path}")
                    break
            
            if checkpoint_path is None:
                # 尝试从 ModelScope 下载
                print("   本地缓存未找到，从 ModelScope 下载模型...")
                os.environ['MODELSCOPE_CACHE'] = './models_cache'
                from modelscope import snapshot_download
                model_dir = snapshot_download('facebook/sam3', cache_dir='./models_cache')
                checkpoint_path = os.path.join(model_dir, "sam3.pt")
            
            print(f"   使用模型: {checkpoint_path}")
            
            # 使用官方 sam3 库加载
            from sam3.model_builder import build_sam3_image_model
            
            # 加载模型
            self.sam3_model = build_sam3_image_model(
                checkpoint_path=checkpoint_path,
                device=self.device,
                load_from_HF=False,  # 不从 HuggingFace 下载，使用本地
                enable_inst_interactivity=True  # 启用交互式分割 (PVS)
            )
            
            # 使用官方 Sam3Processor
            from sam3.model.sam3_image_processor import Sam3Processor
            self.sam3_processor = Sam3Processor(self.sam3_model, device=self.device)
            
            print(f"   ✓ SAM 3 加载成功!")
            self.model_loaded = True
            self.text_model_loaded = True  # SAM 3 原生支持文本
            return True
            
        except Exception as e:
            print(f"   ⚠️ SAM 3 加载失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _load_sam2(self) -> bool:
        """加载 SAM 2.1 模型"""
        try:
            print("🚀 正在加载 SAM 2.1 演示模型...")
            
            project_root = Path(__file__).parent.parent
            sam2_path = project_root / "sam2.1_hiera_large.pt"
            
            if sam2_path.exists():
                try:
                    import torch
                    from sam2.build_sam import build_sam2
                    from sam2.sam2_image_predictor import SAM2ImagePredictor
                    
                    # 临时修改 torch.load 以支持 PyTorch 2.6 的 weights_only 安全特性
                    original_load = torch.load
                    def patched_load(*args, **kwargs):
                        kwargs['weights_only'] = False
                        return original_load(*args, **kwargs)
                    torch.load = patched_load
                    
                    try:
                        # 使用与主应用完全相同的配置路径
                        # 这个路径会被 sam2 库解析为库内置的配置
                        print(f"   使用 SAM 2.1 配置加载...")
                        
                        sam2_model = build_sam2(
                            config_file="configs/sam2.1/sam2.1_hiera_l.yaml",  # 与主应用一致
                            ckpt_path=str(sam2_path),
                            device=self.device,
                            apply_postprocessing=False
                        )
                        self.predictor = SAM2ImagePredictor(sam2_model)
                        print(f"   ✓ SAM 2.1 Large 加载成功")
                        self.model_loaded = True
                        return True
                    finally:
                        # 恢复原始 torch.load
                        torch.load = original_load
                        
                except Exception as e:
                    print(f"   ⚠️ SAM 2.1 加载失败: {e}")
                    
                    # 尝试使用 SAM 2.0 配置
                    try:
                        import torch
                        from sam2.build_sam import build_sam2
                        from sam2.sam2_image_predictor import SAM2ImagePredictor
                        
                        # 临时修改 torch.load
                        original_load = torch.load
                        def patched_load(*args, **kwargs):
                            kwargs['weights_only'] = False
                            return original_load(*args, **kwargs)
                        torch.load = patched_load
                        
                        try:
                            # 用 sam2 (非 2.1) 的 large 配置
                            sam2_model = build_sam2(
                                config_file="sam2_hiera_l.yaml",
                                ckpt_path=str(sam2_path),
                                device=self.device
                            )
                            self.predictor = SAM2ImagePredictor(sam2_model)
                            print(f"   ✓ SAM 2 Large 加载成功")
                            self.model_loaded = True
                            return True
                        finally:
                            torch.load = original_load
                    except Exception as e2:
                        print(f"   ⚠️ SAM 2 本地加载也失败: {e2}")
            
            # 回退到 SAM 1
            sam1_path = project_root / "sam_vit_b_01ec64.pth"
            if sam1_path.exists():
                from segment_anything import sam_model_registry, SamPredictor
                
                sam = sam_model_registry["vit_b"](checkpoint=str(sam1_path))
                sam.to(self.device)
                self.predictor = SamPredictor(sam)
                print(f"   ✓ SAM 1 (vit_b) 加载成功")
                self.model_loaded = True
                return True
            
            print("   ❌ 未找到任何 SAM 模型")
            return False
            
        except Exception as e:
            print(f"❌ 模型加载失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def load_text_model(self) -> bool:
        """加载 Grounding DINO 文本检测模型（用于文本提示分割）"""
        if self.text_model_loaded:
            return True
            
        try:
            print("🔤 正在加载 Grounding DINO（文本提示支持）...")
            
            from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
            
            model_id = "IDEA-Research/grounding-dino-tiny"
            
            self.grounding_processor = AutoProcessor.from_pretrained(model_id)
            self.grounding_model = AutoModelForZeroShotObjectDetection.from_pretrained(model_id)
            self.grounding_model.to(self.device)
            self.grounding_model.eval()
            
            print("   ✓ Grounding DINO 加载成功")
            self.text_model_loaded = True
            return True
            
        except Exception as e:
            print(f"   ⚠️ Grounding DINO 加载失败: {e}")
            print("   提示: pip install transformers")
            return False
    
    def predict_text(
        self,
        text_prompt: str,
        box_threshold: float = 0.25,
        text_threshold: float = 0.25
    ) -> Dict[str, Any]:
        """
        使用文本提示进行分割
        
        Args:
            text_prompt: 文本描述，如 "cat", "building", "道路"
            box_threshold: 检测框置信度阈值
            text_threshold: 文本匹配置信度阈值
            
        Returns:
            Dict 包含 masks, scores, boxes, labels
        """
        if self.current_image is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        # SAM 3: 原生文本支持
        if self.model_version == "sam3":
            return self._predict_text_sam3(text_prompt, box_threshold)
        
        # SAM 2: 使用 Grounding DINO
        # 加载文本模型
        if not self.text_model_loaded:
            if not self.load_text_model():
                raise RuntimeError("文本模型加载失败")
        
        # 使用 Grounding DINO 检测目标
        pil_image = Image.fromarray(self.current_image)
        
        inputs = self.grounding_processor(
            images=pil_image,
            text=text_prompt,
            return_tensors="pt"
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.grounding_model(**inputs)
        
        # 后处理 - 新版本 API 不接受 threshold 参数
        results = self.grounding_processor.post_process_grounded_object_detection(
            outputs,
            inputs.input_ids,
            target_sizes=[pil_image.size[::-1]]
        )[0]
        
        # 手动应用阈值过滤
        boxes = results["boxes"].cpu().numpy()
        scores = results["scores"].cpu().numpy()
        # 兼容新旧版本: 优先使用 text_labels, 回退到 labels
        labels = results.get("text_labels", results.get("labels", []))
        
        # 过滤低分检测
        keep_indices = scores >= box_threshold
        boxes = boxes[keep_indices]
        scores = scores[keep_indices]
        labels = [label for i, label in enumerate(labels) if keep_indices[i]]
        
        if len(boxes) == 0:
            return {
                "masks": [],
                "scores": [],
                "boxes": [],
                "labels": [],
                "best_mask": None,
                "best_score": 0,
                "message": f"未检测到 '{text_prompt}'"
            }
        
        # 使用 SAM 对每个检测框进行分割
        all_masks = []
        all_scores = []
        
        for i, box in enumerate(boxes):
            # 转换为 xyxy 格式
            x1, y1, x2, y2 = box.astype(int)
            
            result = self.predict_box((x1, y1, x2, y2), multimask=False)
            all_masks.append(result["best_mask"])
            all_scores.append(float(scores[i]))
        
        # 合并所有掩膜
        if len(all_masks) > 0:
            combined_mask = np.zeros_like(all_masks[0], dtype=bool)
            for mask in all_masks:
                combined_mask |= mask
        else:
            combined_mask = None
        
        best_idx = np.argmax(all_scores) if all_scores else 0
        
        # 存储分割结果
        if all_masks:
            self._last_masks = all_masks
            self._last_best_mask = combined_mask if combined_mask is not None else all_masks[best_idx]
            self._last_best_score = all_scores[best_idx] if all_scores else 0
            self._last_labels = labels
        
        return {
            "masks": all_masks,
            "scores": all_scores,
            "boxes": boxes.tolist(),
            "labels": labels,
            "best_mask": all_masks[best_idx] if all_masks else None,
            "best_score": all_scores[best_idx] if all_scores else 0,
            "combined_mask": combined_mask,
            "count": len(all_masks)
        }
    
    def _predict_text_sam3(self, text_prompt: str, threshold: float = 0.5) -> Dict[str, Any]:
        """
        SAM 3 原生文本分割 - 支持多类别识别
        
        支持的输入格式:
        - 单个类别: "building"
        - 多个类别(逗号分隔): "building, road, car"
        - 多个类别(分号分隔): "建筑物;道路;车辆"
        - 中英混合: "building, 道路"
        """
        
        if not hasattr(self, 'sam3_state') or self.sam3_state is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        try:
            # 解析多类别输入
            # 支持逗号、分号、中文逗号/顿号分隔
            import re
            categories = re.split(r'[,;，；、]+', text_prompt)
            categories = [c.strip() for c in categories if c.strip()]
            
            if len(categories) == 0:
                return {
                    "masks": [],
                    "scores": [],
                    "boxes": [],
                    "labels": [],
                    "best_mask": None,
                    "best_score": 0,
                    "message": "请输入有效的文本提示"
                }
            
            print(f"   📝 识别类别: {categories}")
            
            all_masks = []
            all_scores = []
            all_boxes = []
            all_labels = []
            
            # 逐个类别进行识别
            for original_category in categories:
                # 翻译中文为英文 (SAM 3 仅支持英文)
                translated = translate_to_english(original_category)
                
                # 设置文本提示
                state = self.sam3_processor.set_text_prompt(translated, self.sam3_state.copy())
                
                # 设置置信度阈值
                state = self.sam3_processor.set_confidence_threshold(threshold, state)
                
                # 获取结果
                masks = state.get("masks", [])
                scores = state.get("scores", [])
                boxes = state.get("boxes", [])
                
                if len(masks) > 0:
                    # 转换并添加到结果
                    for i, (m, s, b) in enumerate(zip(masks, scores, boxes)):
                        mask_np = m[0].cpu().numpy() > 0.5
                        all_masks.append(mask_np)
                        all_scores.append(float(s))
                        all_boxes.append(b.cpu().numpy().tolist())
                        all_labels.append(original_category)  # 使用原始标签
                    
                    print(f"   ✓ '{original_category}': 检测到 {len(masks)} 个目标")
                else:
                    print(f"   ○ '{original_category}': 未检测到目标")
            
            if len(all_masks) == 0:
                return {
                    "masks": [],
                    "scores": [],
                    "boxes": [],
                    "labels": [],
                    "best_mask": None,
                    "best_score": 0,
                    "message": f"未检测到任何目标"
                }
            
            # 合并所有掩膜
            combined_mask = np.zeros_like(all_masks[0], dtype=bool)
            for mask in all_masks:
                combined_mask |= mask
            
            best_idx = np.argmax(all_scores)
            
            # 存储分割结果
            self._last_masks = all_masks
            self._last_best_mask = combined_mask
            self._last_best_score = all_scores[best_idx]
            self._last_labels = all_labels
            
            return {
                "masks": all_masks,
                "scores": all_scores,
                "boxes": all_boxes,
                "labels": all_labels,  # 每个检测的类别标签
                "best_mask": all_masks[best_idx],
                "best_score": all_scores[best_idx],
                "combined_mask": combined_mask,
                "count": len(all_masks),
                "categories": list(set(all_labels))  # 识别到的类别列表
            }
        except Exception as e:
            print(f"⚠️ SAM 3 文本分割失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                "masks": [],
                "scores": [],
                "boxes": [],
                "labels": [],
                "best_mask": None,
                "best_score": 0,
                "message": f"SAM 3 文本分割失败: {e}"
            }
    
    def predict_everything(
        self,
        points_per_side: int = 32,
        pred_iou_thresh: float = 0.86,
        stability_score_thresh: float = 0.92,
        min_mask_region_area: int = 100
    ) -> Dict[str, Any]:
        """
        自动分割（Everything 模式）
        
        Args:
            points_per_side: 采样点密度
            pred_iou_thresh: IoU 阈值
            stability_score_thresh: 稳定性阈值
            min_mask_region_area: 最小区域面积
            
        Returns:
            Dict 包含所有检测到的掩膜
        """
        if self.current_image is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        try:
            # 尝试使用 SAM 2 的自动分割
            from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
            
            if self.auto_mask_generator is None:
                project_root = Path(__file__).parent.parent
                sam2_path = project_root / "sam2.1_hiera_large.pt"
                config_path = project_root / "configs" / "sam2.1" / "sam2.1_hiera_l.yaml"
                
                from sam2.build_sam import build_sam2
                sam2_model = build_sam2(
                    config_file=str(config_path),
                    ckpt_path=str(sam2_path),
                    device=self.device
                )
                
                self.auto_mask_generator = SAM2AutomaticMaskGenerator(
                    model=sam2_model,
                    points_per_side=points_per_side,
                    pred_iou_thresh=pred_iou_thresh,
                    stability_score_thresh=stability_score_thresh,
                    min_mask_region_area=min_mask_region_area
                )
            
            masks_data = self.auto_mask_generator.generate(self.current_image)
            
        except Exception as e:
            print(f"SAM 2 自动分割失败，尝试 SAM 1: {e}")
            
            # 回退到 SAM 1
            from segment_anything import SamAutomaticMaskGenerator
            
            project_root = Path(__file__).parent.parent
            sam1_path = project_root / "sam_vit_b_01ec64.pth"
            
            from segment_anything import sam_model_registry
            sam = sam_model_registry["vit_b"](checkpoint=str(sam1_path))
            sam.to(self.device)
            
            mask_generator = SamAutomaticMaskGenerator(
                model=sam,
                points_per_side=points_per_side,
                pred_iou_thresh=pred_iou_thresh,
                stability_score_thresh=stability_score_thresh,
                min_mask_region_area=min_mask_region_area
            )
            
            masks_data = mask_generator.generate(self.current_image)
        
        # 提取掩膜和分数
        masks = [m["segmentation"] for m in masks_data]
        scores = [m["predicted_iou"] for m in masks_data]
        areas = [m["area"] for m in masks_data]
        
        # 按面积排序
        sorted_indices = np.argsort(areas)[::-1]
        masks = [masks[i] for i in sorted_indices]
        scores = [scores[i] for i in sorted_indices]
        areas = [areas[i] for i in sorted_indices]
        
        return {
            "masks": masks,
            "scores": scores,
            "areas": areas,
            "count": len(masks),
            "best_mask": masks[0] if masks else None,
            "best_score": scores[0] if scores else 0
        }
    
    def set_image(self, image: np.ndarray) -> bool:
        """
        设置要分割的图像
        
        Args:
            image: RGB 图像 (H, W, 3)，值范围 0-255
        """
        if not self.model_loaded:
            raise RuntimeError("模型未加载，请先调用 load_model()")
        
        try:
            # 确保是 uint8
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image = (image * 255).astype(np.uint8)
                else:
                    image = image.astype(np.uint8)
            
            self.current_image = image
            
            if self.model_version == "sam3":
                # SAM 3: 使用 Sam3Processor.set_image
                # 注意: 这一步会计算图像的特征嵌入，需要 2-5 秒（取决于GPU）
                print("   ⏳ 正在计算图像特征嵌入...")
                pil_image = Image.fromarray(image)
                self.sam3_state = self.sam3_processor.set_image(pil_image)
                print("   ✓ 图像特征计算完成")
            else:
                # SAM 2: 使用 predictor 设置图像
                self.predictor.set_image(image)
                
            print(f"   ✓ 图像已设置: {image.shape}")
            return True
        except Exception as e:
            print(f"   ❌ 设置图像失败: {e}")
            return False
    
    def predict_point(
        self,
        points: List[Tuple[int, int]],
        labels: List[int],
        multimask: bool = True
    ) -> Dict[str, Any]:
        """
        使用点提示进行分割
        
        Args:
            points: 点坐标列表 [(x1, y1), (x2, y2), ...]
            labels: 每个点的标签 (1=前景, 0=背景)
            multimask: 是否返回多个掩膜
            
        Returns:
            Dict 包含 masks, scores, 等
        """
        if self.current_image is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        # SAM 3: 使用 Sam3Tracker
        if self.model_version == "sam3":
            return self._predict_point_sam3(points, labels, multimask)
        
        # SAM 2: 使用原有逻辑
        point_coords = np.array(points)
        point_labels = np.array(labels)
        
        masks, scores, logits = self.predictor.predict(
            point_coords=point_coords,
            point_labels=point_labels,
            multimask_output=multimask
        )
        
        # 选择最佳掩膜
        best_idx = np.argmax(scores)
        best_mask = masks[best_idx]
        best_score = scores[best_idx]
        
        # 存储分割结果（用于后续矢量化）
        self._last_masks = masks
        self._last_best_mask = best_mask
        self._last_best_score = float(best_score)
        self._last_labels = labels

        return {
            "masks": masks,
            "scores": scores.tolist(),
            "best_mask": best_mask,
            "best_score": float(best_score),
            "logits": logits
        }
    
    def _predict_point_sam3(
        self,
        points: List[Tuple[int, int]],
        labels: List[int],
        multimask: bool = True
    ) -> Dict[str, Any]:
        """SAM 3 点击分割 - 使用 inst_interactive_predictor (PVS)"""
        
        if not hasattr(self, 'sam3_state') or self.sam3_state is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        # SAM 3 官方 API 暂时不支持点击分割（PVS 需要 inst_interactive_predictor）
        # 但我们可以将点转换为小框来模拟
        # 创建一个以点为中心的小框
        boxes = []
        img_h = self.sam3_state.get("original_height", self.current_image.shape[0])
        img_w = self.sam3_state.get("original_width", self.current_image.shape[1])
        
        for (x, y), label in zip(points, labels):
            if label == 1:  # 正样本点
                # 创建一个小框 (5x5 像素)
                box_size = 10
                x_min = max(0, x - box_size)
                y_min = max(0, y - box_size)
                x_max = min(img_w, x + box_size)
                y_max = min(img_h, y + box_size)
                
                # 转换为归一化的 cxcywh 格式
                cx = (x_min + x_max) / 2.0 / img_w
                cy = (y_min + y_max) / 2.0 / img_h
                w = (x_max - x_min) / img_w
                h = (y_max - y_min) / img_h
                boxes.append([cx, cy, w, h])
        
        if not boxes:
            return {
                "masks": [],
                "scores": [],
                "best_mask": None,
                "best_score": 0,
                "logits": None
            }
        
        # 使用框提示（将点转换为小框）
        try:
            state = self.sam3_state.copy()
            for box in boxes:
                state = self.sam3_processor.add_geometric_prompt(box, True, state)
            
            # 获取结果
            masks = state.get("masks", [])
            scores = state.get("scores", [])
            boxes_out = state.get("boxes", [])
            
            if len(masks) == 0:
                return {
                    "masks": [],
                    "scores": [],
                    "best_mask": None,
                    "best_score": 0,
                    "logits": None
                }
            
            # 转换为 numpy
            all_masks = [m[0].cpu().numpy() > 0.5 for m in masks]
            all_scores = [float(s) for s in scores]
            
            best_idx = np.argmax(all_scores)
            
            # 存储分割结果
            self._last_masks = all_masks
            self._last_best_mask = all_masks[best_idx]
            self._last_best_score = all_scores[best_idx]
            self._last_labels = ["point_prompt"]
            
            return {
                "masks": all_masks,
                "scores": all_scores,
                "best_mask": all_masks[best_idx],
                "best_score": all_scores[best_idx],
                "logits": None
            }
        except Exception as e:
            print(f"⚠️ SAM 3 点击分割失败: {e}")
            return {
                "masks": [],
                "scores": [],
                "best_mask": None,
                "best_score": 0,
                "logits": None
            }
    
    def predict_box(
        self,
        box: Tuple[int, int, int, int],
        multimask: bool = False
    ) -> Dict[str, Any]:
        """
        使用框提示进行分割
        
        Args:
            box: 边界框 (x1, y1, x2, y2)
            multimask: 是否返回多个掩膜
            
        Returns:
            Dict 包含 masks, scores, 等
        """
        if self.current_image is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        # SAM 3: 使用 Sam3Tracker
        if self.model_version == "sam3":
            return self._predict_box_sam3(box, multimask)
        
        # SAM 2: 使用原有逻辑
        box_array = np.array(box)
        
        masks, scores, logits = self.predictor.predict(
            box=box_array,
            multimask_output=multimask
        )
        
        best_idx = np.argmax(scores)
        best_mask = masks[best_idx]
        best_score = scores[best_idx]
        
        # 存储分割结果
        self._last_masks = masks
        self._last_best_mask = best_mask
        self._last_best_score = float(best_score)
        self._last_labels = ["box_prompt"]

        return {
            "masks": masks,
            "scores": scores.tolist(),
            "best_mask": best_mask,
            "best_score": float(best_score),
            "logits": logits
        }
    
    def _predict_box_sam3(
        self,
        box: Tuple[int, int, int, int],
        multimask: bool = False
    ) -> Dict[str, Any]:
        """SAM 3 框选分割 - 使用 Sam3Processor.add_geometric_prompt"""
        
        if not hasattr(self, 'sam3_state') or self.sam3_state is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        try:
            # 获取图像尺寸
            img_h = self.sam3_state.get("original_height", self.current_image.shape[0])
            img_w = self.sam3_state.get("original_width", self.current_image.shape[1])
            
            # 转换 xyxy 像素坐标为归一化的 cxcywh 格式
            x1, y1, x2, y2 = box
            cx = (x1 + x2) / 2.0 / img_w
            cy = (y1 + y2) / 2.0 / img_h
            w = (x2 - x1) / img_w
            h = (y2 - y1) / img_h
            
            normalized_box = [cx, cy, w, h]
            
            # 添加框提示
            state = self.sam3_processor.add_geometric_prompt(normalized_box, True, self.sam3_state.copy())
            
            # 获取结果
            masks = state.get("masks", [])
            scores = state.get("scores", [])
            
            if len(masks) == 0:
                return {
                    "masks": [],
                    "scores": [],
                    "best_mask": None,
                    "best_score": 0,
                    "logits": None
                }
            
            # 转换为 numpy
            all_masks = [m[0].cpu().numpy() > 0.5 for m in masks]
            all_scores = [float(s) for s in scores]
            
            best_idx = np.argmax(all_scores)
            
            # 存储分割结果
            self._last_masks = all_masks
            self._last_best_mask = all_masks[best_idx]
            self._last_best_score = all_scores[best_idx]
            self._last_labels = ["box_prompt"]
            
            return {
                "masks": all_masks,
                "scores": all_scores,
                "best_mask": all_masks[best_idx],
                "best_score": all_scores[best_idx],
                "logits": None
            }
        except Exception as e:
            print(f"⚠️ SAM 3 框选分割失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                "masks": [],
                "scores": [],
                "best_mask": None,
                "best_score": 0,
                "logits": None
            }
    
    def predict_combined(
        self,
        points: Optional[List[Tuple[int, int]]] = None,
        labels: Optional[List[int]] = None,
        box: Optional[Tuple[int, int, int, int]] = None,
        multimask: bool = True
    ) -> Dict[str, Any]:
        """
        使用组合提示进行分割（点 + 框）
        
        Args:
            points: 点坐标列表
            labels: 点标签列表
            box: 边界框
            multimask: 是否返回多个掩膜
        """
        if self.current_image is None:
            raise RuntimeError("请先调用 set_image() 设置图像")
        
        point_coords = np.array(points) if points else None
        point_labels = np.array(labels) if labels else None
        box_array = np.array(box) if box else None
        
        masks, scores, logits = self.predictor.predict(
            point_coords=point_coords,
            point_labels=point_labels,
            box=box_array,
            multimask_output=multimask
        )
        
        best_idx = np.argmax(scores)
        best_mask = masks[best_idx]
        best_score = scores[best_idx]
        
        # 存储分割结果
        self._last_masks = masks
        self._last_best_mask = best_mask
        self._last_best_score = float(best_score)
        self._last_labels = labels

        return {
            "masks": masks,
            "scores": scores.tolist(),
            "best_mask": best_mask,
            "best_score": float(best_score),
            "logits": logits
        }
    
    def mask_to_base64(
        self, 
        mask: np.ndarray, 
        color: Tuple[int, int, int, int] = (0, 120, 255, 180),
        draw_contour: bool = True,
        contour_thickness: int = 3,
        contour_color: Tuple[int, int, int, int] = None
    ) -> str:
        """
        将掩膜转换为带透明度的 PNG base64，并绘制轮廓
        
        Args:
            mask: 布尔掩膜
            color: RGBA 填充颜色 (默认更鲜艳的蓝色)
            draw_contour: 是否绘制轮廓
            contour_thickness: 轮廓线宽度
            contour_color: 轮廓颜色 (RGBA)，默认为填充色的深色版本
            
        Returns:
            Base64 编码的 PNG 图像
        """
        import cv2
        
        h, w = mask.shape
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[mask] = color
        
        # 绘制轮廓使边界更清晰
        if draw_contour:
            mask_uint8 = mask.astype(np.uint8) * 255
            contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 默认轮廓颜色：填充色的加深版本，完全不透明
            if contour_color is None:
                contour_color = (
                    min(255, int(color[0] * 0.6)),  # R 更深
                    min(255, int(color[1] * 0.6)),  # G 更深
                    min(255, int(color[2] * 1.2)),  # B 略亮
                    255  # 完全不透明
                )
            
            # 在 RGBA 图像上绘制轮廓
            cv2.drawContours(rgba, contours, -1, contour_color, contour_thickness)
        
        img = Image.fromarray(rgba, 'RGBA')
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    def get_mask_overlay(
        self,
        mask: np.ndarray,
        alpha: float = 0.5,
        color: Tuple[int, int, int] = (0, 120, 255)
    ) -> np.ndarray:
        """
        生成掩膜叠加图像
        
        Args:
            mask: 布尔掩膜
            alpha: 透明度
            color: RGB 颜色
            
        Returns:
            叠加后的 RGB 图像
        """
        if self.current_image is None:
            raise RuntimeError("请先设置图像")
        
        overlay = self.current_image.copy()
        overlay[mask] = (
            (1 - alpha) * overlay[mask] + alpha * np.array(color)
        ).astype(np.uint8)
        
        return overlay
    
    def get_contour_image(
        self,
        mask: np.ndarray,
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """
        生成带轮廓的图像
        """
        import cv2
        
        if self.current_image is None:
            raise RuntimeError("请先设置图像")
        
        result = self.current_image.copy()
        
        # 找到轮廓
        mask_uint8 = mask.astype(np.uint8) * 255
        contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # 绘制轮廓
        cv2.drawContours(result, contours, -1, color, thickness)
        
        return result


# 单例模式
_demo_instance: Optional[SAM2Demo] = None


def get_sam_demo() -> SAM2Demo:
    """获取或创建 SAM Demo 实例"""
    global _demo_instance
    
    if _demo_instance is None:
        _demo_instance = SAM2Demo()
    
    return _demo_instance


def create_sam_demo(device: str = "cuda", model_version: str = "sam2") -> SAM2Demo:
    """
    创建新的 SAM Demo 实例
    
    Args:
        device: 设备 ("cuda" 或 "cpu")
        model_version: 模型版本 ("sam2" 或 "sam3")
    """
    global _demo_instance
    _demo_instance = SAM2Demo(device=device, model_version=model_version)
    return _demo_instance
