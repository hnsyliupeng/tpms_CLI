# 生物启发式晶格结构生成系统 - 项目深度分析报告

## 项目概述

本报告深入分析了四个核心生物启发式3D建模项目，为构建统一的晶格结构生成应用提供技术基础。

---

## 1. Bioinspired123D - 生成式3D建模框架

### 核心功能
Bioinspired123D是一个将自然语言描述转换为可执行Blender Python脚本的生成式代理框架。

### 技术架构

| 组件 | 功能 | 文件位置 |
|------|------|----------|
| Bio3D LLM | 微调的语言模型生成Blender代码 | `training/finetune_bio3d.py` |
| RAG系统 | 检索增强生成 | `notebooks/scripts/inference/text_rag.py` |
| Blender执行器 | 执行生成的脚本 | `notebooks/scripts/inference/blender_exec.py` |
| VLM Critic | 视觉验证生成结果 | `notebooks/scripts/inference/vlm_critic.py` |

### 关键算法

```python
# 提示构建策略
def build_generation_prompt(text, mode="design"):
    if mode == "design":
        query = f"Write Blender Python code for a {text}"
    elif mode == "direct":
        query = text
    
    # RAG上下文构建
    if rag_enabled:
        context_block = rag.build_context(query, k=top_k)
    
    prompt = (
        "You are a Blender scripting assistant.\n\n"
        f"{context_block}\n\n"
        f"User request: {query}\n\n"
        "Generate ONLY valid Blender Python code.\n"
    )
```

### 生物结构类型
- **管状结构 (Tubular)**: 类血管、导管结构
- **螺旋结构 (Helical)**: DNA螺旋、蜗牛壳
- **细胞结构 (Cellular)**: 蜂窝、骨小梁
- **混合架构**: 组合多种生物特征

---

## 2. blender-tpms - TPMS表面生成器

### 核心功能
Blender插件，用于生成三周期最小表面(TPMS)晶格结构。

### TPMS数学方程

| 表面类型 | 数学方程 | 特性 |
|----------|----------|------|
| **Gyroid** | sin(x)cos(y) + sin(y)cos(z) + sin(z)cos(x) | 各向同性，高连通性 |
| **Schwarz P** | cos(x) + cos(y) + cos(z) | 立方对称，简单结构 |
| **Schwarz D** | sin(x)sin(y)sin(z) + sin(x)cos(y)cos(z) + ... | 金刚石结构 |
| **Neovius** | 3(cos(x)+cos(y)+cos(z)) + 4cos(x)cos(y)cos(z) | 复杂孔洞结构 |
| **Schoen IWP** | 2(cos(x)cos(y)+cos(y)cos(z)+cos(z)cos(x)) - (cos(2x)+cos(2y)+cos(2z)) | 体心立方 |

### 核心类结构

```python
class Tpms:
    """三周期最小表面几何"""
    def __init__(self, part="sheet", surface="gyroid", cell_size=1.0, 
                 repeat_cell=1, resolution=20, offset=0.0):
        self.surface_function = getattr(surfaces, surface)
        self._compute_tpms_field()
    
    def vtk_sheet(self):  # 片状表面
        return self.grid.clip_scalar(scalars="upper_surface")
    
    def vtk_upper_skeletal(self):  # 上骨架
        return self.grid.clip_scalar(scalars="upper_surface", invert=False)
    
    def vtk_lower_skeletal(self):  # 下骨架
        return self.grid.clip_scalar(scalars="lower_surface")
```

### 坐标系统
- **笛卡尔坐标**: 标准TPMS
- **圆柱坐标**: `CylindricalTpms` 类
- **球坐标**: `SphericalTpms` 类

---

## 3. LatticeWorks - 晶格结构工具箱

### 核心功能
MATLAB工具箱，用于创建和定制晶格结构、多形态晶格和梯度晶格。

### 关键功能

| 功能模块 | 描述 | 示例文件 |
|----------|------|----------|
| TPMS线性梯度 | 密度沿方向变化 | `DEMO_0001_TPMS_Linear_Gradient.m` |
| 多形态TPMS | 不同TPMS类型过渡 | `DEMO_0002_SF_Multi_Morphology_TPMS.m` |
| 圆柱排列 | 圆柱坐标系晶格 | `DEMO_0008_Gyroid_Cylindrical_Arrangment.m` |
| 密度映射 | 基于场分布的非均匀晶格 | `DEMO_0013_Mapping_Density_Distribution.m` |
| FEA集成 | ABAQUS/FEBio有限元分析 | `DEMO_0015_FEA_ABAQUS_Twisted_Cylindrical_Gyroid.m` |

### TPMS圆柱坐标生成

```matlab
function [f,v,c,S,X,Y,Z,r,phi] = TPMS_LCS(inputStruct)
    % 参数解析
    r1 = inputStruct.size(1);  % 内径
    r2 = inputStruct.size(2);  % 外径
    theta = inputStruct.size(3); % 角度范围
    z = inputStruct.size(4);   % 高度
    
    % 坐标网格
    [r_aux, phi, Z] = meshgrid(rRange, phiRange, zRange);
    
    % 计算实际半径
    r = (r2)*r_aux + (r1)*(1 - r_aux);
    
    % 缩放坐标
    kx = (2*pi*a)*r_aux;
    ky = b*phi;
    kz = (2*pi*c)*Z;
    
    % TPMS方程 (以Gyroid为例)
    S = sin(kx).*cos(ky) + sin(ky).*cos(kz) + cos(kx).*sin(kz);
end
```

---

## 4. CadQuery - 参数化CAD建模

### 核心功能
基于Open CASCADE Technology (OCCT)的Python参数化3D CAD建模库。

### 关键特性

| 特性 | 描述 | 优势 |
|------|------|------|
| Workplane | 工作平面概念 | 直观的2D→3D建模流程 |
| Selectors | 实体选择器 | 基于拓扑的智能选择 |
| Chainable Ops | 链式操作 | 流畅的API设计 |
| OCCT内核 | NURBS/样条支持 | 工业级精度 |

### 核心API

```python
from cadquery import Workplane

# 参数化建模示例
result = (
    Workplane("XY")
    .box(10, 10, 10)           # 创建基础盒子
    .faces(">Z")               # 选择顶面
    .workplane()               # 在选面上创建工作平面
    .hole(5, depth=5)          # 创建孔
    .edges("|Z")               # 选择垂直边
    .fillet(1)                 # 倒角
)

# 导出
result.val().exportStl("model.stl")
result.val().exportStep("model.step")
```

---

## 5. Artisan-Core - 高级晶格建模

### 核心功能
隐式建模框架，支持保角变形和场融合。

### 关键模块

| 模块 | 文件 | 功能 |
|------|------|------|
| Lattice | `Artisan/Lattice/Lattice.py` | 晶格单元定义 |
| FieldLattice | `Artisan/Lattice/FieldLattice.py` | 场驱动的晶格 |
| FieldMerge | `Artisan/fieldopt/fieldmerge.py` | 场融合操作 |
| Conformal | `Artisan/Conformal.py` | 保角变形 |

### 晶格类型支持
- **BCC (体心立方)**: 高强度结构
- **FCC (面心立方)**: 高密度填充
- **Octet**: 八重结构
- **Icosahedral**: 二十面体几何

---

## 6. CLI-Anything Blender Agent Harness

### 架构设计

```
┌──────────────────────────────────────────┐
│         CLI-Anything Blender              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │  Scene   │ │ Objects  │ │ Materials│  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘  │
│       │             │            │        │
│  ┌────┴─────────────┴────────────┴─────┐ │
│  │       JSON Scene Description         │ │
│  └─────────────────┬───────────────────┘ │
│                    │                      │
│  ┌─────────────────┴───────────────────┐ │
│  │     bpy Script Generation            │ │
│  │  blender --background --python       │ │
│  └─────────────────────────────────────┘ │
└──────────────────────────────────────────┘
```

### 核心模块

| 模块 | 功能 |
|------|------|
| `scene.py` | 场景创建、保存、配置 |
| `objects.py` | 基础物体添加、变换 |
| `materials.py` | Principled BSDF材质 |
| `modifiers.py` | 8种修改器支持 |
| `lighting.py` | 相机、灯光设置 |
| `animation.py` | 关键帧动画 |
| `render.py` | Cycles/EEVEE渲染 |

---

## 集成策略

### 技术路线

1. **TPMS核心引擎**: 采用blender-tpms的TPMS数学定义
2. **参数化建模**: 使用CadQuery的Workplane API
3. **梯度功能**: 参考LatticeWorks的MATLAB实现翻译为Python
4. **生物启发**: 集成Bioinspired123D的LLM生成能力
5. **质量保证**: 借鉴CLI-Anything的测试框架

### 数据流架构

```
自然语言提示
      │
      ▼
┌─────────────────┐
│ Bioinspired3D   │  文本→Blender代码
│ LLM + RAG       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ TPMS Generator  │  Gyroid/Schwarz/Neovius
│ + Gradients     │  线性/圆柱/球形梯度
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ CadQuery        │  精确布尔运算
│ Boolean Ops     │  拓扑验证
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Blender         │  体素重网格
│ Voxel Remesh    │  Laplacian平滑
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Export          │  STL/OBJ/STEP
│ + Metadata      │  结构类型/梯度信息
└─────────────────┘
```

---

## 下一步实施

1. 创建统一Python API接口
2. 实现TPMS生成器（含梯度）
3. 实现支撑晶格生成器
4. 实现生物启发结构模板
5. 构建质量验证管道
6. 开发测试套件
