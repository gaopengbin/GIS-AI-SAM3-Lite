# 🚀 GIS-AI SAM3 Lite (便携版)

<div align="center">

![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)
![Python](https://img.shields.io/badge/Python-3.11-green.svg)
![PyTorch](https://img.shields.io/badge/PyTorch-2.5+-red.svg)
![License](https://img.shields.io/badge/license-MIT-orange.svg)

**基于 SAM 3 的智能 GIS 分割工具 - 开箱即用的便携版**

[快速开始](#-快速开始) • [功能特点](#-功能特点) • [详细文档](docs/USER_GUIDE.md) • [数据处理管道](docs/DATA_PROCESSING_PIPELINE.md)

</div>

---

## 🎯 一键运行，无需配置

### 第一次使用

```
1. 双击运行 "first_install.bat"  (自动下载 Python、安装依赖)
2. 双击运行 "start_backend.bat"   (启动后端服务)
3. 自动打开浏览器，开始使用！
```

**就是这么简单！** ✨

---

## ✨ 功能特点

### 🎯 文本语义分割 (SAM 3 独有)
直接用**自然语言**描述目标，AI 自动识别和分割
```
输入: "建筑物, 道路, 水体"
输出: 自动识别并分类显示
```

### 🗺️ GeoTIFF 专业支持
- 上传遥感影像（.tif/.tiff）
- 自动读取地理坐标和 CRS
- **大文件智能处理**：自动降采样 / 分块处理
- 导出带坐标的 **GeoJSON** 矢量文件
- 可直接导入 QGIS、ArcGIS

### 🏗️ 建筑物规整化 (Frame Field Learning)
基于 **projectRegularization** 项目的深度学习规整化算法：
- 使用 **GAN (生成对抗网络)** 将不规则建筑物掩膜转为几何规则的多边形
- **Encoder-Generator 架构**：编码器提取 RGB+Mask 特征，生成器输出规整化结果
- 支持 **GPU 批量处理**加速，自动按建筑物尺寸分组优化
- 输出**横平竖直**的建筑物轮廓，符合地图制图规范

> 📖 **算法来源**: [projectRegularization](https://github.com/zorzi-s/projectRegularization)  
> 📄 **论文**: *"Regularization of Building Boundaries in Satellite Images Using Adversarial and Regularized Losses"*

### 🖱️ 交互式分割
- 点击提示：左键前景，右键背景
- 框选提示：拖拽绘制边界框
- 实时显示分割结果

### 📐 数据标准化处理管道
完整的 4 阶段数据处理流程：
1. **掩膜预处理** - 形态学操作、噪声去除
2. **矢量化** - 轮廓提取、多边形创建
3. **几何优化** - Douglas-Peucker 简化、边界平滑
4. **拓扑处理** - 拓扑检查、属性计算

### 🌍 多语言支持
支持中英文等多种语言，自动翻译处理

---

## 🚀 快速开始

### 生产模式（推荐）

```batch
# 1. 首次安装（仅需一次）
双击: first_install.bat
  → 自动下载 Python
  → 自动安装依赖
  → 自动构建前端

# 2. 日常启动
双击: start_backend.bat
  → 自动打开浏览器
  → 访问 http://localhost:8000
```

### 开发模式（开发者）

```batch
# 1. 首次安装
双击: first_install.bat

# 2. 启动后端
双击: start_backend.bat

# 3. 启动前端开发服务
双击: scripts/start_frontend.bat
  → 支持热更新
  → 访问 http://localhost:3001
```

### 访问地址

| 地址 | 说明 |
|------|------|
| http://localhost:8000 | 生产模式（后端+前端静态文件） |
| http://localhost:3001 | 开发模式（前端开发服务） |
| http://localhost:8000/docs | Swagger API 文档 |
| http://localhost:8000/health | 健康检查接口 |

---

## 🎬 使用演示

### 1. 文本分割（推荐）

```
上传图片 → 输入 "建筑物, 道路" → 点击分割 → 查看结果
```

### 2. GeoTIFF 工作流

```
上传 .tif → 选择处理模式 → 输入 "建筑物" → 自动生成 GeoJSON → 下载导入 GIS
```

**处理模式**：
- `auto` - 自动选择（推荐）
- `downsample` - 降采样模式（快速预览）
- `tiling` - 分块处理模式（高精度，支持超大文件）

### 3. 交互式分割

```
上传图片 → 开启交互模式 → 点击/框选目标 → 点击分割
```

### 4. 建筑物规整化

```
分割建筑物 → 点击规整化 → 获得横平竖直的建筑物轮廓
```

---

## 📂 项目结构

```
GIS-AI-SAM3-Lite/
│
├── 📜 启动脚本 (双击运行)
│   ├── first_install.bat     ⭐ 第一次使用，安装环境
│   ├── start_backend.bat     ⭐ 启动后端服务
│   ├── start_dev.bat         开发模式（后端+前端热重载）
│   └── menu.bat              菜单式启动
│
├── 🔧 scripts/ 工具脚本
│   ├── start_frontend.bat    单独启动前端
│   ├── build_frontend.bat    构建生产版本
│   ├── update_deps.bat       更新依赖包
│   ├── clean_cache.bat       清理临时文件
│   ├── check_env.bat         检查环境
│   └── pack.bat              打包分发
│
├── 🐍 Python 环境
│   └── python/               内嵌 Python 3.11 (自动下载)
│
├── 🤖 AI 模型
│   └── models_cache/         SAM 3 模型 (首次运行时自动下载)
│
├── 💻 核心源代码
│   ├── app.py                FastAPI 后端入口
│   ├── config.py             全局配置
│   ├── api/                  API 路由模块
│   │   ├── sam_routes.py     SAM 分割接口
│   │   ├── geotiff_routes.py GeoTIFF 处理接口
│   │   └── regularization_routes.py  规整化接口
│   ├── core/                 核心处理逻辑
│   │   ├── sam_predictor.py  SAM 预测器
│   │   ├── geotiff_processor.py  GeoTIFF 处理器
│   │   └── processing/       数据标准化处理管道
│   │       ├── pipeline.py         处理流程
│   │       ├── mask_preprocessor.py  掩膜预处理
│   │       ├── vectorizer.py         矢量化
│   │       ├── geometry_optimizer.py 几何优化
│   │       └── topology_processor.py 拓扑处理
│   ├── modules/              功能模块
│   │   ├── sam_demo.py       SAM 演示模块
│   │   ├── geotiff_utils.py  GeoTIFF 工具
│   │   └── regularization/   建筑物规整化模块
│   └── utils/                工具函数
│
├── 🎨 frontend/              Vue 3 前端源码
│   ├── src/
│   │   ├── App.vue           主组件
│   │   └── views/            页面组件
│   └── vite.config.js        Vite 配置
│
├── 📦 sam3/                  SAM 3 模型源码
│
├── 📊 数据目录
│   ├── temp/                 临时文件
│   │   └── raster_temp/      GeoTIFF 临时文件
│   └── results/              输出结果
│       └── geojson/          GeoJSON 文件
│
└── 📖 docs/ 文档
    ├── USER_GUIDE.md         用户手册
    ├── INSTALL_GUIDE.md      安装指南
    ├── PACKAGE_GUIDE.md      打包指南
    ├── PORTABLE_DESIGN.md    便携版设计文档
    └── DATA_PROCESSING_PIPELINE.md  数据处理管道文档
```

---

## ⚙️ GPU 自动检测

程序会自动检测您的 GPU 并安装对应版本：

| GPU 型号 | PyTorch 版本 | CUDA 版本 |
|---------|--------------|-----------|
| **RTX 50 系列** (5090/5080等) | Nightly 2.10+ | CUDA 12.8 |
| **RTX 20/30/40 系列** | Stable 2.5.1 | CUDA 12.1 |
| **无 NVIDIA GPU** | CPU 版本 | - |

> 如有 GPU，请确保已安装 [NVIDIA 驱动](https://www.nvidia.com/Download/index.aspx)

---

## 📊 系统要求

### 最低配置
- Windows 10/11
- 8 GB RAM
- 10 GB 硬盘空间
- **无需预装 Python**（自动下载）

### 推荐配置
- 16 GB RAM
- NVIDIA RTX GPU (8GB+ 显存)
- 20 GB SSD 空间

---

## 🛠️ API 接口

### 核心 API

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/sam_demo/set_image` | POST | 设置待分割图像 |
| `/api/sam_demo/segment` | POST | 点击/框选分割 |
| `/api/sam_demo/segment_text` | POST | 文本语义分割 |
| `/api/sam_demo/upload_geotiff` | POST | 上传 GeoTIFF |
| `/api/sam_demo/segment_geotiff` | POST | GeoTIFF 分割 |
| `/api/sam_demo/segment_geotiff_tiling` | POST | 分块处理（异步） |
| `/api/regularization/process` | POST | 建筑物规整化 |
| `/api/task/{task_id}` | GET | 查询异步任务状态 |
| `/health` | GET | 健康检查 |

**完整文档**: 访问 http://localhost:8000/docs

---

## 📦 打包分发

### 自动打包工具

```batch
# 检查项目完整性
双击: scripts/check_env.bat

# 打包项目
双击: scripts/pack.bat

选择打包模式:
  1. 开发者分发包 (推荐，50-100 MB)
  2. 完整便携包 (5-10 GB)
  3. 仅源代码包 (10-20 MB)
```

**详细说明**: 查看 [打包指南](docs/PACKAGE_GUIDE.md)

---

## 🔧 技术栈

### 后端
- **Python 3.11** - 主要开发语言
- **FastAPI** - 高性能 Web 框架
- **PyTorch 2.5+** - 深度学习框架
- **SAM 3** - Segment Anything Model 3
- **rasterio** - GeoTIFF 栅格数据处理
- **Shapely** - 几何对象操作
- **pyproj** - 坐标转换
- **OpenCV** - 图像处理和轮廓提取

### 前端
- **Vue 3** - 渐进式 JavaScript 框架
- **Vite** - 下一代前端构建工具
- **Tailwind CSS** - 原子化 CSS 框架
- **Leaflet** - 交互式地图库

---

## ❓ 常见问题

### Q: 首次启动很慢？
**A**: 首次运行会下载 SAM 3 模型（2-4 GB），请耐心等待。后续启动会快很多。

### Q: 提示 "未找到 GPU"？
**A**: 检查是否安装了 NVIDIA 驱动。无 GPU 也可运行（CPU 模式），但速度较慢。

### Q: 如何卸载？
**A**: 直接删除整个文件夹即可，不会留下任何残留文件。

### Q: 分割结果不准确？
**A**: 
1. 使用更具体的描述（如 "红色汽车" 而非 "汽车"）
2. 调整 `box_threshold` 和 `text_threshold` 参数
3. 尝试使用英文提示词（更精准）
4. 对于建筑物，可使用规整化功能优化轮廓

### Q: 大文件处理很慢？
**A**: 
1. 选择 `downsample` 模式进行快速预览
2. 使用 `tiling` 模式进行高精度分块处理
3. 确保有足够的显存（建议 8GB+）

### Q: GeoJSON 坐标不正确？
**A**: 确保上传的 GeoTIFF 文件包含正确的地理参考信息（CRS）。

**更多问题**: 查看 [用户手册](docs/USER_GUIDE.md)

---

## 📚 详细文档

| 文档 | 说明 |
|------|------|
| [用户手册](docs/USER_GUIDE.md) | 完整使用说明 |
| [安装指南](docs/INSTALL_GUIDE.md) | 手动安装步骤 |
| [打包指南](docs/PACKAGE_GUIDE.md) | 打包分发说明 |
| [便携版设计](docs/PORTABLE_DESIGN.md) | 技术设计文档 |
| [数据处理管道](docs/DATA_PROCESSING_PIPELINE.md) | 掩膜→矢量处理流程 |

---

## 🆚 与原项目的区别

此便携版从 GIS-AI 项目中抽离，专注于 SAM 3 核心功能：

| 功能 | 原项目 GIS-AI | 便携版 SAM3 Lite |
|------|---------------|------------------|
| 开箱即用 | 需要配置环境 | ✅ 一键启动 |
| Python 依赖 | 需要预装 | ✅ 内嵌自动安装 |
| GPU 自动检测 | 手动配置 | ✅ 自动识别 |
| SAM 3 文本分割 | ✓ | ✅ |
| GeoTIFF 支持 | ✓ | ✅ |
| 交互式分割 | ✓ | ✅ |
| 建筑物规整化 | - | ✅ (新增) |
| 数据处理管道 | - | ✅ (新增) |
| 分块处理大文件 | - | ✅ (新增) |
| SAM 2.1 | ✓ | - |
| 完整 GIS 功能 | ✓ | - |

---

## 🧠 建筑物规整化算法详解

### 算法原理

本项目集成的建筑物规整化功能基于 **projectRegularization** 开源项目，使用深度学习方法将不规则的建筑物分割掩膜转换为几何规则的多边形。

#### 网络架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    Encoder-Generator 架构                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   输入                    编码器                    生成器       │
│  ┌──────────┐           ┌──────────┐           ┌──────────┐    │
│  │ RGB图像  │──┐        │          │           │ ResNet   │    │
│  │ (3通道)  │  ├──拼接──│ Encoder  │──特征图──│ 残差块x8 │──输出│
│  │          │  │        │ (下采样) │           │ (上采样) │    │
│  ├──────────┤  │        └──────────┘           └──────────┘    │
│  │ Mask掩膜 │──┘                                               │
│  │ (2通道)  │        256通道特征图 (1/4分辨率)     2通道输出     │
│  └──────────┘                                                  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 核心组件

| 组件 | 说明 |
|------|------|
| **Encoder** | 编码器网络，输入 RGB(3通道)+Mask(2通道one-hot)，输出 256 通道特征图 |
| **GeneratorResNet** | 生成器网络，包含 8 个残差块，将特征图转换为规整化掩膜 |
| **Discriminator** | 判别器网络（仅训练时使用），判别生成结果的真实性 |

#### 处理流程

1. **建筑物检测** - 使用 `skimage.measure.regionprops` 提取各建筑物区域
2. **尺寸分组** - 按建筑物大小分为小型(≤256)、中型(256-512)、大型(>512)
3. **批量推理** - 小/中型建筑物 GPU 批量处理，大型建筑物单独处理
4. **结果合并** - 将规整化结果写回原图对应位置

### 原始仓库

| 项目 | 链接 |
|------|------|
| **GitHub** | [zorzi-s/projectRegularization](https://github.com/zorzi-s/projectRegularization) |
| **论文** | *"Regularization of Building Boundaries in Satellite Images Using Adversarial and Regularized Losses"* |
| **作者** | Stefano Zorzi et al. |

### 模型文件

规整化功能需要预训练模型，位于 `modules/regularization/saved_models_gan/` 目录：

| 文件 | 说明 |
|------|------|
| `E140000_e1` | Encoder 编码器权重 (140000 轮训练) |
| `E140000_net` | Generator 生成器权重 |

### 配置参数

在 `config.py` 中可调整规整化相关参数：

```python
# 规整化批处理大小 (根据GPU显存调整)
# RTX 5090: 48-64, RTX 4090: 32, RTX 3090: 24, 小显存: 8-16
REGULARIZATION_BATCH_SIZE = 32
```

### 使用示例

```python
from modules.regularization import load_model, regularization

# 加载模型
model, device = load_model()

# 对分割掩膜进行规整化
result = regularization(
    rgb=rgb_image,           # RGB 图像 (H, W, 3)
    ins_segmentation=mask,   # 分割掩膜
    model=model,
    device=device,
    in_mode="semantic",      # 输入模式: semantic/instance
    out_mode="semantic",     # 输出模式: semantic/instance
    min_size=10,             # 最小建筑物像素数
    batch_size=32            # 批处理大小
)
```

---

## 🔄 更新日志

### v1.1.0 (2025-12-03)
- ✨ 新增建筑物规整化功能（GAN 模型）
- ✨ 新增数据标准化处理管道（4 阶段处理）
- ✨ 新增大文件分块处理模式
- 🚀 优化 GeoTIFF 处理性能
- 🐛 修复多边形拓扑问题

### v1.0.0 (2025-11-15)
- 🎉 初始版本发布
- SAM 3 文本语义分割
- GeoTIFF 支持
- 交互式分割

---

## 📄 许可证

MIT License - 自由使用、修改和分发

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

<div align="center">

**GIS-AI SAM3 Lite** - 让 AI 分割触手可及 ✨

Made with ❤️ by GIS-AI Team

</div>
