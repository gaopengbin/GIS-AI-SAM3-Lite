# 数据标准化处理管道设计文档

## 概述

本文档描述了 GIS-AI SAM3 Lite 中的数据标准化处理管道，用于将 SAM 模型输出的分割掩膜转换为高质量的 GIS 矢量数据。

## 处理流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         数据标准化处理管道                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────┐ │
│   │  掩膜预处理   │ -> │   矢量化     │ -> │  几何优化    │ -> │ 拓扑处理  │ │
│   │  Stage 1     │    │  Stage 2     │    │  Stage 3     │    │ Stage 4  │ │
│   └──────────────┘    └──────────────┘    └──────────────┘    └──────────┘ │
│         │                   │                   │                   │       │
│         ▼                   ▼                   ▼                   ▼       │
│   • 形态学操作         • 轮廓提取          • Douglas-Peucker    • 拓扑检查  │
│   • 噪声去除           • 多边形创建        • 边界平滑           • 属性计算  │
│   • 孔洞填充           • 环方向修正        • 角度正则化         • 空间索引  │
│   • 面积过滤           • 有效性验证        • 边界优化           • 质量报告  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 阶段1: 掩膜预处理 (Mask Preprocessing)

### 目标
清理和优化 SAM 模型输出的原始掩膜，去除噪声并填充空洞。

### 处理步骤

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 形态学开运算 | 去除小噪声点 |
| 2 | 形态学闭运算 | 填充小孔洞 |
| 3 | 面积过滤 | 去除过小的区域 |
| 4 | 孔洞填充 | 填充内部孔洞 |

### 配置参数

```python
@dataclass
class ProcessingConfig:
    # 掩膜预处理参数
    morph_kernel_size: int = 3        # 形态学核大小
    min_area: int = 100               # 最小面积阈值 (像素)
    fill_holes: bool = True           # 是否填充孔洞
    max_hole_area: int = 500          # 最大孔洞面积
```

### 代码位置
`core/processing/mask_preprocessor.py`

### 关键方法

```python
class MaskPreprocessor:
    def preprocess(self, mask: np.ndarray) -> np.ndarray:
        """完整预处理流程"""
        
    def apply_morphology(self, mask: np.ndarray) -> np.ndarray:
        """形态学操作"""
        
    def filter_by_area(self, mask: np.ndarray) -> np.ndarray:
        """面积过滤"""
        
    def fill_holes(self, mask: np.ndarray) -> np.ndarray:
        """孔洞填充"""
```

---

## 阶段2: 矢量化 (Vectorization)

### 目标
将二值掩膜转换为矢量多边形，处理轮廓提取和环方向。

### 处理步骤

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 轮廓提取 | 使用 OpenCV findContours |
| 2 | 多边形创建 | 创建 Shapely Polygon |
| 3 | 层级处理 | 处理外环和内环 |
| 4 | 方向修正 | 确保符合 GIS 规范 |
| 5 | 有效性验证 | 验证几何有效性 |

### 轮廓层级处理

```
外环 (顺时针) ──┐
               │
  内环1 (逆时针) ├── 组合成 Polygon with holes
               │
  内环2 (逆时针) ┘
```

### 配置参数

```python
@dataclass
class ProcessingConfig:
    # 矢量化参数
    contour_approx: float = 0.001     # 轮廓近似精度
    min_ring_area: int = 50           # 最小环面积
```

### 代码位置
`core/processing/vectorizer.py`

### 关键方法

```python
class Vectorizer:
    def vectorize(self, mask: np.ndarray) -> List[Polygon]:
        """掩膜转多边形"""
        
    def extract_contours(self, mask: np.ndarray) -> Tuple[list, np.ndarray]:
        """提取轮廓和层级"""
        
    def contours_to_polygons(self, contours, hierarchy) -> List[Polygon]:
        """轮廓转多边形，处理内外环"""
        
    def fix_ring_orientation(self, polygon: Polygon) -> Polygon:
        """修正环方向"""
```

---

## 阶段3: 几何优化 (Geometry Optimization)

### 目标
简化和优化多边形几何，提高数据质量和减小数据量。

### 处理步骤

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | Douglas-Peucker 简化 | 减少顶点数量 |
| 2 | 边界平滑 | Chaikin 算法平滑 |
| 3 | 角度正则化 | 规整接近直角的角 |
| 4 | 边界优化 | 去除尖角和自相交 |

### Douglas-Peucker 简化

```
原始多边形                    简化后
    *---*                       *---*
   /     \                     /     \
  *       *        -->        *       *
   \     /                     \     /
    *---*                       *---*
(多个冗余点)                  (保留关键点)
```

### 配置参数

```python
@dataclass
class ProcessingConfig:
    # 几何优化参数
    simplify_tolerance: float = 1.0   # 简化容差 (像素)
    smooth_iterations: int = 2        # 平滑迭代次数
    regularize_angles: bool = True    # 是否正则化角度
    angle_threshold: float = 10.0     # 角度阈值 (度)
```

### 代码位置
`core/processing/geometry_optimizer.py`

### 关键方法

```python
class GeometryOptimizer:
    def optimize(self, geometry: BaseGeometry) -> BaseGeometry:
        """完整优化流程"""
        
    def simplify(self, geometry: BaseGeometry) -> BaseGeometry:
        """Douglas-Peucker 简化"""
        
    def smooth(self, geometry: BaseGeometry) -> BaseGeometry:
        """Chaikin 边界平滑"""
        
    def regularize(self, geometry: BaseGeometry) -> BaseGeometry:
        """角度正则化"""
```

---

## 阶段4: 拓扑与属性处理 (Topology & Attributes)

### 目标
检查和修复拓扑问题，计算几何属性，生成质量报告。

### 处理步骤

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 拓扑检查 | 检测自相交、重叠等问题 |
| 2 | 拓扑修复 | 自动修复拓扑问题 |
| 3 | 属性计算 | 计算面积、周长、形状因子 |
| 4 | 空间索引 | 构建 R-tree 索引 |
| 5 | 质量报告 | 生成质量评估报告 |

### 拓扑问题类型

| 问题 | 描述 | 修复方法 |
|------|------|----------|
| 自相交 | 边界与自身相交 | buffer(0) |
| 重复点 | 连续重复顶点 | simplify(0) |
| 无效环 | 环点数不足 | 移除无效环 |
| 零面积 | 面积为零的多边形 | 过滤移除 |

### 属性计算

```python
{
    "area": 1234.56,           # 面积 (平方米)
    "perimeter": 456.78,       # 周长 (米)
    "shape_index": 1.23,       # 形状指数
    "compactness": 0.85,       # 紧凑度
    "bbox": [x1, y1, x2, y2],  # 边界框
    "centroid": [cx, cy],      # 质心
    "vertex_count": 42         # 顶点数
}
```

### 配置参数

```python
@dataclass
class ProcessingConfig:
    # 拓扑处理参数
    check_topology: bool = True       # 是否检查拓扑
    fix_topology: bool = True         # 是否自动修复
    compute_attributes: bool = True   # 是否计算属性
    build_spatial_index: bool = True  # 是否构建空间索引
```

### 代码位置
`core/processing/topology_processor.py`

### 关键方法

```python
class TopologyProcessor:
    def process(self, geometries: List[BaseGeometry]) -> Tuple[List, List[dict]]:
        """完整拓扑处理"""
        
    def check_topology(self, geometry: BaseGeometry) -> List[str]:
        """拓扑检查"""
        
    def fix_topology(self, geometry: BaseGeometry) -> BaseGeometry:
        """拓扑修复"""
        
    def compute_attributes(self, geometry: BaseGeometry) -> dict:
        """属性计算"""
```

---

## 处理管道 (Pipeline)

### 整体架构

```python
class ProcessingPipeline:
    """数据处理管道 - 协调各阶段处理器"""
    
    def __init__(self, config: ProcessingConfig = None):
        self.config = config or ProcessingConfig()
        self.mask_preprocessor = MaskPreprocessor(self.config)
        self.vectorizer = Vectorizer(self.config)
        self.geometry_optimizer = GeometryOptimizer(self.config)
        self.topology_processor = TopologyProcessor(self.config)
```

### 代码位置
`core/processing/pipeline.py`

### 使用示例

```python
from core.processing import ProcessingPipeline, ProcessingConfig

# 创建配置
config = ProcessingConfig(
    min_area=200,
    simplify_tolerance=1.5,
    smooth_iterations=3
)

# 创建管道
pipeline = ProcessingPipeline(config)

# 处理掩膜
result = pipeline.process(mask, transform=geo_transform)

# 获取结果
if result.success:
    geometries = result.geometries      # 处理后的几何
    attributes = result.attributes      # 属性信息
    geojson = result.to_geojson()       # GeoJSON 格式
    
    # 质量报告
    print(f"处理成功: {result.quality_report.valid_count} 个有效要素")
    print(f"面积总计: {result.quality_report.total_area:.2f}")
```

---

## 坐标转换

### 像素坐标 → 地理坐标

处理管道支持通过仿射变换将像素坐标转换为地理坐标：

```python
# GeoTIFF 仿射变换矩阵
transform = rasterio.transform.from_bounds(
    west, south, east, north, width, height
)

# 处理时传入变换参数
result = pipeline.process(mask, transform=transform, crs="EPSG:4326")
```

### 坐标工具函数

```python
from utils.geo_utils import (
    transform_coordinates,  # 坐标系转换
    pixel_to_geo,          # 像素坐标转地理坐标
    calculate_area         # 计算地理面积
)
```

---

## 质量报告

### QualityReport 结构

```python
@dataclass
class QualityReport:
    total_features: int = 0      # 总要素数
    valid_count: int = 0         # 有效要素数
    invalid_count: int = 0       # 无效要素数
    fixed_count: int = 0         # 修复的要素数
    removed_count: int = 0       # 移除的要素数
    total_area: float = 0.0      # 总面积
    total_vertices: int = 0      # 总顶点数
    processing_time: float = 0.0 # 处理时间 (秒)
    errors: List[str] = None     # 错误信息
    warnings: List[str] = None   # 警告信息
```

### 质量指标

| 指标 | 说明 | 计算方式 |
|------|------|----------|
| 有效率 | 有效要素占比 | valid_count / total_features |
| 简化率 | 顶点减少比例 | 1 - (final_vertices / original_vertices) |
| 修复率 | 自动修复占比 | fixed_count / invalid_count |

---

## 性能优化

### 批处理

对于多个掩膜的处理，建议使用批处理模式：

```python
results = pipeline.process_batch(masks, transforms)
```

### 并行处理

大量要素时启用并行处理：

```python
config = ProcessingConfig(
    parallel_processing=True,
    max_workers=4
)
```

### 内存管理

- 大型掩膜分块处理
- 及时释放中间结果
- 使用生成器模式

---

## 文件结构

```
core/processing/
├── __init__.py              # 模块导出
├── config.py                # 配置类定义
├── pipeline.py              # 处理管道
├── mask_preprocessor.py     # 阶段1: 掩膜预处理
├── vectorizer.py            # 阶段2: 矢量化
├── geometry_optimizer.py    # 阶段3: 几何优化
└── topology_processor.py    # 阶段4: 拓扑处理
```

---

## 依赖库

| 库 | 版本 | 用途 |
|----|------|------|
| numpy | >=1.20 | 数组操作 |
| opencv-python | >=4.5 | 图像处理、轮廓提取 |
| shapely | >=2.0 | 几何操作 |
| rasterio | >=1.3 | 栅格数据读写 |
| pyproj | >=3.0 | 坐标转换 |

---

## 扩展开发

### 添加新的处理阶段

1. 在 `core/processing/` 创建新模块
2. 实现处理器类，包含 `process()` 方法
3. 在 `pipeline.py` 中集成新处理器
4. 更新 `ProcessingConfig` 添加相关参数

### 自定义几何优化

```python
class CustomOptimizer(GeometryOptimizer):
    def custom_operation(self, geometry):
        # 自定义操作
        pass
    
    def optimize(self, geometry):
        geometry = super().optimize(geometry)
        geometry = self.custom_operation(geometry)
        return geometry
```

---

## 版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| 1.0 | 2025-12-01 | 初始版本，完成四阶段处理管道 |

---

## 参考资料

- [Shapely 文档](https://shapely.readthedocs.io/)
- [OpenCV 轮廓检测](https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html)
- [Douglas-Peucker 算法](https://en.wikipedia.org/wiki/Ramer%E2%80%93Douglas%E2%80%93Peucker_algorithm)
- [GeoJSON 规范](https://geojson.org/)
