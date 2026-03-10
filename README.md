# Bioinspired Lattice Studio

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Status: Active](https://img.shields.io/badge/Status-Active-brightgreen.svg)]()

## 概述

**Bioinspired Lattice Studio** 是一个集成化的生物启发式晶格结构生成系统，整合了以下开源项目的核心功能：

- **Bioinspired123D**: 自然语言驱动的3D建模
- **blender-tpms**: TPMS表面生成
- **LatticeWorks**: 梯度晶格
- **CadQuery**: 参数化CAD建模
- **Artisan-Core**: 高级晶格建模

## 核心功能

### 1. TPMS生成 (25+表面类型)

| 类型 | 描述 | 应用 |
|------|------|------|
| Gyroid | 各向同性，高连通性 | 轻量化结构 |
| Schwarz P | 立方对称，简单结构 | 过滤器 |
| Schwarz D | 金刚石结构 | 热交换器 |
| Neovius | 复杂孔洞结构 | 生物支架 |
| Schoen IWP | 体心立方 | 声学超材料 |

### 2. 支撑晶格

- **BCC (体心立方)**: 高强度轻质结构
- **FCC (面心立方)**: 高密度填充
- **Octet**: 八重结构，优异力学性能
- **Simple Cubic**: 简单立方

### 3. 生物启发结构 (16种类型)

- 骨小梁 (Trabecular): 不规则孔隙网络
- 珍珠层 (Nacre): 砖-灰浆层叠结构
- 骨骼 (Bone): 皮质骨+松质骨复合
- DNA螺旋: 双螺旋结构
- 血管网络: 分支管状结构
- Voronoi细胞: 自然多边形分区

### 4. 梯度功能

- 线性梯度、径向梯度、球形梯度
- 圆柱梯度、角度梯度
- 扭曲和弯曲变换

## 快速开始

### 安装

```bash
pip install -r requirements.txt
```

### 基本使用

```python
from lattice_studio import LatticeStudio

# 创建工作室实例
studio = LatticeStudio()

# 生成Gyroid结构
mesh = studio.create_tpms(
    surface_type="gyroid",
    cell_size=1.0,
    repeat_cell=2,
    resolution=40,
    offset=0.5
)

# 验证网格
result = studio.validate()
print(f"有效: {result.is_valid}")

# 导出模型
studio.export_all_formats("my_model")
```

## 项目结构

```
├── lattice_studio/           # 核心模块
│   ├── tpms.py              # TPMS生成
│   ├── lattices.py          # 支撑晶格
│   ├── bioinspired.py       # 生物结构
│   ├── gradient.py          # 梯度场
│   ├── boolean.py           # 布尔运算
│   ├── export.py            # 导出
│   ├── validation.py        # 验证
│   └── app.py               # 主应用
├── output_lattices/         # 输出模型
├── tests/                   # 测试
├── docs/                    # 文档
└── scripts/                 # Blender脚本
```

## 数学基础

### TPMS方程

单元尺寸 $L$，波数 $k = 2\pi/L$

**Gyroid**:
$$U_G = \sin(kx)\cos(ky) + \sin(ky)\cos(kz) + \sin(kz)\cos(kx)$$

**Schwarz P**:
$$U_P = \cos(kx) + \cos(ky) + \cos(kz)$$

### 梯度映射

**线性梯度**:
$$t(z) = t_{\min} + (t_{\max} - t_{\min}) \cdot \frac{z - Z_{\min}}{Z_{\max} - Z_{\min}}$$

## 导出格式

- **STL**: 3D打印标准格式
- **OBJ**: 通用3D格式
- **JSON**: 结构化数据
- **VTK**: 科学可视化

## 测试

```bash
python3 tests/test_simple.py
```

## 许可证

MIT License

## 致谢

- [Bioinspired123D](https://github.com/lamm-mit/Bioinspired123D)
- [blender-tpms](https://github.com/kmarchais/blender-tpms)
- [LatticeWorks](https://github.com/mahtab-vafaee/LatticeWorks)
- [CadQuery](https://github.com/CadQuery/cadquery)
