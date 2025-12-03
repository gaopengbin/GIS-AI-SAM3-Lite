# GIS-AI SAM3 Lite - 用户手册

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/Python-3.11-green.svg)
![License](https://img.shields.io/badge/license-MIT-orange.svg)

**基于 SAM 3 的智能分割工具 - 便携版**

[快速开始](#快速开始) • [功能特点](#功能特点) • [使用说明](#使用说明) • [常见问题](#常见问题)

</div>

---

## 📦 快速开始

### 第一次使用（首次安装）

1. **双击运行**: `首次安装.bat`
   - 自动下载内嵌 Python 3.11
   - 自动检测 GPU 并安装对应 PyTorch 版本
   - 安装所有依赖包
   - 约需 10-20 分钟（取决于网络速度）

2. **等待安装完成**
   - 看到 "安装完成！" 即可进入下一步

### 日常使用

**方式一：生产模式（推荐）**
- 双击 `启动后端.bat` - 启动应用
- 自动打开浏览器访问 http://localhost:8000
- 前端已构建为静态文件，由后端直接提供

**方式二：开发模式**
- 双击 `启动后端.bat` - 启动 API 服务
- 双击 `启动前端.bat` - 启动前端开发服务
- 访问 http://localhost:3001（支持热更新）

---

## ⚙️ GPU 支持说明

本程序会自动检测您的 GPU 型号并安装对应版本：

| GPU 类型 | PyTorch 版本 | 说明 |
|---------|-------------|------|
| **RTX 50 系列** (5090/5080/5070等) | PyTorch Nightly + CUDA 12.8 | 最新一代，需要最新支持 |
| **RTX 20/30/40 系列** | PyTorch Stable + CUDA 12.1 | 主流 GPU |
| **无 NVIDIA GPU** | PyTorch CPU 版本 | 可正常运行，速度较慢 |

> **注意**: 如有 NVIDIA GPU，请确保已安装最新显卡驱动
> - 下载地址: https://www.nvidia.com/Download/index.aspx

---

## ✨ 功能特点

### 1. 文本语义分割 (SAM 3 独有)

直接使用**自然语言**描述要分割的目标：

```
示例输入:
- 单个类别: "建筑物"、"道路"、"cat"
- 多个类别: "建筑物, 道路, 水体"
```

**支持中英文**，自动翻译处理

### 2. GeoTIFF 支持

- 上传 `.tif` 或 `.tiff` 遥感影像
- 自动识别地理坐标信息
- 输出带坐标的 **GeoJSON** 矢量文件
- 可直接导入 GIS 软件（QGIS、ArcGIS 等）

### 3. 交互式分割

- **点击提示**: 左键添加前景点，右键添加背景点
- **框选提示**: 拖拽绘制边界框
- 实时显示分割结果

---

## 📖 使用说明

### 基础分割流程

1. **上传图像**
   - 点击 "选择图片" 或拖拽图片到界面
   - 支持格式: JPG、PNG、TIF

2. **选择分割方式**

   **方式 A: 文本分割（推荐）**
   - 在文本框输入目标名称，如: `建筑物, 道路`
   - 点击 "执行分割"
   - 自动识别并分类显示

   **方式 B: 交互式分割**
   - 开启 "交互式分割" 开关
   - 在图像上点击或框选目标区域
   - 点击 "执行分割"

3. **查看结果**
   - 不同类别用不同颜色显示
   - 查看分割精度评分

### GeoTIFF 工作流程

1. **上传 GeoTIFF**
   - 选择遥感影像文件 (`.tif`)
   - 系统自动读取坐标信息

2. **文本分割**
   - 输入要提取的地物: `建筑物`
   - 系统自动生成 GeoJSON

3. **下载结果**
   - 点击 "下载 GeoJSON"
   - 文件保存在 `results/geojson/` 目录

4. **导入 GIS 软件**
   - QGIS: 拖拽 `.geojson` 文件到地图
   - ArcGIS: 添加矢量数据 → 选择 GeoJSON

---

## 📂 目录说明

```
GIS-AI-SAM3-Lite/
├── 首次安装.bat          ⭐ 第一次使用，安装环境
├── 启动应用.bat          ⭐ 一键启动（前后端）
├── 启动后端.bat          单独启动后端 API
├── 启动前端.bat          单独启动前端（开发）
├── 构建前端.bat          构建前端生产版本
├── 更新依赖.bat          更新依赖包
├── 清理缓存.bat          清理临时文件
│
├── python/               内嵌 Python 环境（自动下载）
├── venv/                 虚拟环境（自动创建）
├── models_cache/         SAM 3 模型缓存（自动下载）
│   └── facebook/sam3/    约 2-4 GB
│
├── temp/                 临时文件
│   └── raster_temp/      上传的栅格文件
│
├── results/              输出结果
│   └── geojson/          导出的 GeoJSON 文件
│
├── frontend/             前端代码
│   ├── src/              Vue 3 源码
│   └── dist/             构建后的静态文件
│
├── modules/              业务模块
│   ├── sam_demo.py       SAM 3 核心功能
│   └── geotiff_utils.py  GeoTIFF 处理
│
└── sam3/                 SAM 3 源码
```

---

## 🔧 配置文件说明

### `config.py` - 主配置文件

```python
# 模型设备
MODEL_DEVICE = "cuda"  # 或 "cpu"

# 模型缓存目录
MODEL_CACHE_DIR = Path("models_cache")

# 临时文件目录
RASTER_TEMP_DIR = Path("temp/raster_temp")

# 结果输出目录
GEOJSON_DIR = Path("results/geojson")
```

---

## ❓ 常见问题

### Q1: 首次启动很慢？
**A**: 首次运行会自动下载 SAM 3 模型（2-4 GB），请耐心等待。
- 模型下载完成后会缓存在 `models_cache/` 目录
- 后续启动会快很多

### Q2: 提示 "未找到 NVIDIA GPU"？
**A**: 请检查：
1. 是否安装了 NVIDIA 显卡驱动？
2. 驱动版本是否支持 CUDA 12+？
3. 如无 GPU，程序会使用 CPU 模式（速度较慢）

### Q3: 分割结果不准确？
**A**: 建议：
1. **调整阈值**: 降低 `box_threshold` 和 `text_threshold`
2. **更具体的描述**: `"红色汽车"` 比 `"汽车"` 更准确
3. **使用英文**: 英文提示词通常更准确（系统会自动翻译）

### Q4: 前端无法访问？
**A**: 检查：
1. 后端是否正常启动？访问 http://localhost:8000/health
2. 前端是否正常启动？访问 http://localhost:3001
3. 端口是否被占用？可在 `vite.config.js` 中修改端口

### Q5: 如何卸载？
**A**: 直接删除整个 `GIS-AI-SAM3-Lite` 文件夹即可
- 所有文件都在项目文件夹内，不会污染系统

### Q6: 更新到新版本？
**A**: 
1. 备份 `models_cache/` 目录（可选，避免重新下载模型）
2. 下载新版本解压
3. 将备份的 `models_cache/` 复制回来
4. 运行 `首次安装.bat` 重新安装

### Q7: 网络下载太慢？
**A**: 可选方案：
1. 使用镜像源（修改 `首次安装.bat` 中的 pip 源）
2. 找朋友拷贝已下载的 `models_cache/` 目录

---

## 🚀 进阶使用

### 生产模式部署

如需部署给其他用户或生产环境：

1. **构建前端**
   ```bash
   双击运行: 构建前端.bat
   ```

2. **启动后端**
   ```bash
   双击运行: 启动后端.bat
   ```

3. **访问应用**
   - 直接访问: http://localhost:8000
   - 后端会自动提供静态文件，无需前端开发服务

### API 接口调用

后端提供 RESTful API，可用于二次开发：

**API 文档**: http://localhost:8000/docs

**示例接口**:
- `POST /api/sam_demo/set_image` - 上传图像
- `POST /api/sam_demo/segment_text` - 文本分割
- `POST /api/sam_demo/segment` - 交互式分割
- `POST /api/sam_demo/upload_geotiff` - 上传 GeoTIFF

### 自定义配置

修改 `config.py` 可自定义：
- 模型设备 (GPU/CPU)
- 缓存目录
- 输出目录
- API 端口（需同时修改 `app.py`）

---

## 📊 系统要求

### 最低配置
- **操作系统**: Windows 10/11
- **内存**: 8 GB RAM
- **硬盘**: 10 GB 可用空间
- **Python**: 自动安装（无需预装）

### 推荐配置
- **内存**: 16 GB RAM
- **显卡**: NVIDIA RTX 系列 (8GB+ 显存)
- **硬盘**: SSD，20 GB+ 可用空间

---

## 📝 技术栈

### 后端
- Python 3.11
- FastAPI (Web 框架)
- PyTorch (深度学习)
- SAM 3 (分割模型)
- rasterio (GeoTIFF 处理)

### 前端
- Vue 3
- Vite (构建工具)
- Tailwind CSS (样式)
- Leaflet (地图显示)

---

## 📄 许可证

MIT License - 自由使用、修改和分发

---

## 🆘 获取帮助

- **文档**: 查看 `docs/` 目录
- **日志**: 查看启动窗口的输出信息
- **检查健康**: 访问 http://localhost:8000/health

---

<div align="center">

**GIS-AI SAM3 Lite** - 让 AI 分割触手可及

Made with ❤️ by GIS-AI Team

</div>
