# GIS-AI SAM3 Lite 安装指南

## 系统要求

- **操作系统**: Windows 10/11
- **Python**: 3.11.x（推荐 3.11.9）
- **GPU**: NVIDIA 显卡（CUDA 支持）
  - 常规显卡: RTX 20/30/40 系列 → 使用稳定版 PyTorch
  - **RTX 50 系列 (如 RTX 5090)**: 需要 PyTorch Nightly 版本（2.10+）

---

## 遇到的问题总结

### 问题 1: RTX 5090 不支持稳定版 PyTorch

**现象**: 
```
RuntimeError: CUDA error: no kernel image is available for execution on the device
```

**原因**: 
RTX 50 系列使用 Blackwell 架构 (SM 100+)，目前稳定版 PyTorch (2.5.1) 尚未支持。

**解决方案**:
必须安装 PyTorch Nightly 版本（2.10.0.dev+），支持 CUDA 12.8：
```bash
pip install --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
```

> ⚠️ 如果 pip 安装超时失败，可以从已有的工作环境手动复制 `torch*` 相关包。

---

### 问题 2: PROJ 数据库找不到

**现象**:
```
ERROR 1: PROJ: proj_create_from_database: Cannot find proj.db
```

**原因**:
`rasterio` 依赖 PROJ 库进行坐标转换，但环境变量未正确设置。

**解决方案**:
在 `app.py` 启动时设置 `PROJ_LIB` 环境变量：
```python
import os
import pyproj
proj_data_dir = pyproj.datadir.get_data_dir()
os.environ['PROJ_LIB'] = proj_data_dir
```

---

### 问题 3: 临时文件和结果文件路径问题

**现象**:
当从不同目录启动应用时，`temp/` 和 `results/` 文件夹可能创建在错误的位置。

**原因**:
代码中使用了相对路径 `Path("temp/...")` 和 `Path("results/...")`。

**解决方案**:
使用 `config.py` 中基于 `__file__` 定义的绝对路径：
```python
BASE_DIR = Path(__file__).parent
TEMP_DIR = BASE_DIR / "temp"
RESULTS_DIR = BASE_DIR / "results"
```

---

## 完整安装步骤

### 步骤 1: 创建虚拟环境

```powershell
cd G:\code\GIS-AI\GIS-AI-SAM3-Lite
python -m venv venv
.\venv\Scripts\activate
```

### 步骤 2: 安装 PyTorch

**常规显卡 (RTX 20/30/40 系列)**:
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

**RTX 50 系列 (RTX 5090 等)**:
```bash
pip install --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
```

### 步骤 3: 安装其他依赖

```bash
pip install -r requirements.txt
```

### 步骤 4: 安装 SAM3 模块

```bash
pip install -e sam3/
```

### 步骤 5: 验证安装

```powershell
.\venv\Scripts\python.exe -c "import torch; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'N/A')"
```

预期输出（RTX 5090 示例）:
```
PyTorch: 2.10.0.dev20251122+cu128
CUDA: True
GPU: NVIDIA GeForce RTX 5090
```

---

## requirements.txt 说明

```txt
# ==================== 核心依赖 ====================
numpy>=1.24.0,<2.0.0          # 数值计算，限制 <2.0 避免兼容性问题
pillow>=10.0.0                 # 图像处理

# ==================== GeoTIFF 支持 ====================
rasterio>=1.3.0                # 栅格数据读写
shapely>=2.0.0                 # 几何操作
pyproj>=3.5.0                  # 坐标转换（提供 PROJ 数据库）

# ==================== AI 核心（单独安装） ====================
# torch>=2.3.1                 # ⚠️ 不要在这里指定！需根据 GPU 单独安装
# torchvision>=0.15.0          # ⚠️ 随 torch 一起安装

# ==================== 翻译支持 ====================
translators>=5.8.0             # 多语言文本翻译

# ==================== Grounding DINO ====================
transformers>=4.30.0           # Hugging Face Transformers

# ==================== Web 服务 ====================
fastapi>=0.100.0               # Web 框架
uvicorn[standard]>=0.23.0      # ASGI 服务器
python-multipart>=0.0.6        # 文件上传支持
aiofiles>=23.0.0               # 异步文件操作

# ==================== 工具 ====================
tqdm>=4.65.0                   # 进度条
```

---

## 目录结构

```
GIS-AI-SAM3-Lite/
├── venv/                      # Python 虚拟环境
├── app.py                     # FastAPI 后端入口
├── config.py                  # 配置文件（路径、设备等）
├── requirements.txt           # 依赖列表
├── sam3/                      # SAM3 模型代码
├── modules/                   # 业务模块
│   ├── sam_demo.py           # SAM3 演示模块
│   └── geotiff_utils.py      # GeoTIFF 处理
├── frontend/                  # Vue3 前端
├── temp/                      # 临时文件（自动创建）
│   └── raster_temp/          # 上传的栅格文件
├── results/                   # 结果文件（自动创建）
│   └── geojson/              # 导出的 GeoJSON
└── models_cache/              # 模型缓存
```

---

## 常见问题

### Q: pip install torch 超时怎么办？

A: 使用国内镜像或手动下载：
```bash
# 使用清华镜像
pip install torch torchvision -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或者从已有环境复制（适用于 Nightly 版本）
# 复制 venv/Lib/site-packages/torch* 相关文件夹
```

### Q: 如何确认 GPU 是否正常工作？

A: 运行以下命令：
```python
import torch
print(torch.cuda.is_available())  # 应该返回 True
print(torch.cuda.get_device_name(0))  # 显示 GPU 名称
```

### Q: 启动时报 PROJ 错误？

A: 确保 `app.py` 中有以下代码：
```python
import pyproj
import os
os.environ['PROJ_LIB'] = pyproj.datadir.get_data_dir()
```
