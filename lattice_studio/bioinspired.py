"""
生物启发式结构生成器

基于Bioinspired123D项目的生物结构模板:
- 管状结构 (Tubular): 类血管、导管
- 螺旋结构 (Helical): DNA螺旋、蜗牛壳
- 细胞结构 (Cellular): 蜂窝、骨小梁
- 分层结构 (Layered): 珍珠层、木头细胞
- 混合架构 (Hybrid): 组合多种生物特征
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
from enum import Enum
import math


class BIO_STRUCTURE_TYPE(Enum):
    """生物结构类型"""
    # 管状结构
    TUBULAR_VASCULAR = "tubular_vascular"  # 血管状
    TUBULAR_HONEYCOMB = "tubular_honeycomb"  # 管状蜂窝
    TUBULAR_BRANCHING = "tubular_branching"  # 分支管状
    
    # 螺旋结构
    HELICAL_DNA = "helical_dna"  # DNA双螺旋
    HELICAL_SHELL = "helical_shell"  # 蜗牛壳螺旋
    HELICAL_FIBER = "helical_fiber"  # 螺旋纤维
    
    # 细胞结构
    CELLULAR_TRABECULAR = "cellular_trabecular"  # 骨小梁
    CELLULAR_HONEYCOMB = "cellular_honeycomb"  # 蜂窝
    CELLULAR_VORONOI = "cellular_voronoi"  # Voronoi细胞
    CELLULAR_FOAM = "cellular_foam"  # 泡沫结构
    
    # 分层结构
    LAYERED_NACRE = "layered_nacre"  # 珍珠层
    LAYERED_WOOD = "layered_wood"  # 木头细胞
    LAYERED_SCALES = "layered_scales"  # 鳞片结构
    
    # 混合结构
    HYBRID_BONE = "hybrid_bone"  # 骨骼结构
    HYBRID_SHELL = "hybrid_shell"  # 贝壳结构
    HYBRID_SPONGE = "hybrid_sponge"  # 海绵结构


@dataclass
class BioStructureConfig:
    """生物结构配置"""
    structure_type: BIO_STRUCTURE_TYPE = BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR
    scale: float = 1.0
    resolution: int = 40
    # 管状结构参数
    tube_radius: float = 0.1
    tube_length: float = 1.0
    branching_factor: int = 3
    # 螺旋结构参数
    helix_radius: float = 0.3
    helix_pitch: float = 0.5
    helix_turns: float = 3.0
    # 细胞结构参数
    cell_size: float = 0.2
    cell_variation: float = 0.1
    porosity: float = 0.7
    # 分层结构参数
    layer_count: int = 10
    layer_thickness: float = 0.05
    brick_aspect_ratio: float = 2.0


class BioStructure:
    """
    生物启发式结构生成器
    
    基于自然界的生物结构模式，生成参数化几何
    """
    
    def __init__(self, config: Optional[BioStructureConfig] = None):
        self.config = config or BioStructureConfig()
        self._vertices = None
        self._faces = None
    
    def generate_tubular_vascular(self) -> Dict:
        """
        生成血管状管状结构
        
        特征:
        - 主干管道
        - 分支网络
        - 渐变直径
        
        Returns:
            几何数据
        """
        config = self.config
        vertices = []
        faces = []
        
        # 主管道
        n_main = config.resolution
        n_circle = 24
        
        for i in range(n_main):
            t = i / (n_main - 1)
            z = t * config.tube_length
            
            # 渐变半径
            r = config.tube_radius * (1 - 0.3 * t)
            
            # 圆形截面
            for j in range(n_circle):
                theta = 2 * np.pi * j / n_circle
                x = r * np.cos(theta)
                y = r * np.sin(theta)
                vertices.append([x, y, z])
        
        # 主管道面
        for i in range(n_main - 1):
            for j in range(n_circle):
                j_next = (j + 1) % n_circle
                v0 = i * n_circle + j
                v1 = i * n_circle + j_next
                v2 = (i + 1) * n_circle + j_next
                v3 = (i + 1) * n_circle + j
                faces.append([v0, v1, v2, v3])
        
        # 分支管道
        branch_idx = n_main * n_circle
        branch_positions = [0.3, 0.5, 0.7]  # 分支位置
        
        for bp in branch_positions:
            branch_i = int(bp * n_main)
            branch_z = bp * config.tube_length
            branch_r = config.tube_radius * 0.5
            
            for i in range(n_main // 3):
                t = i / (n_main // 3 - 1)
                z = branch_z + t * config.tube_length * 0.3
                
                r = branch_r * (1 - 0.5 * t)
                
                for j in range(n_circle):
                    theta = 2 * np.pi * j / n_circle + np.pi / 6  # 偏移角度
                    x = config.tube_radius * 1.2 + r * np.cos(theta)
                    y = r * np.sin(theta)
                    vertices.append([x, y, z])
        
        self._vertices = np.array(vertices) * config.scale
        self._faces = np.array(faces)
        
        return {
            'vertices': self._vertices,
            'faces': self._faces,
            'type': 'tubular_vascular'
        }
    
    def generate_helical_dna(self) -> Dict:
        """
        生成DNA双螺旋结构
        
        特征:
        - 双螺旋主链
        - 横向连接
        - 碱基对表示
        
        Returns:
            几何数据
        """
        config = self.config
        vertices = []
        faces = []
        
        n_points = config.resolution * 4
        n_circle = 12
        
        # 两条螺旋链
        for chain in range(2):
            chain_offset = np.pi if chain == 1 else 0
            
            for i in range(n_points):
                t = i / (n_points - 1)
                theta = 2 * np.pi * config.helix_turns * t + chain_offset
                z = t * config.helix_pitch * config.helix_turns
                
                x = config.helix_radius * np.cos(theta)
                y = config.helix_radius * np.sin(theta)
                
                # 管道截面
                for j in range(n_circle):
                    phi = 2 * np.pi * j / n_circle
                    
                    # 切向量
                    dx = -np.sin(theta)
                    dy = np.cos(theta)
                    
                    # 法向量
                    nx = np.cos(theta)
                    ny = np.sin(theta)
                    
                    # 截面圆
                    r_tube = config.tube_radius * 0.3
                    px = x + r_tube * (np.cos(phi) * nx - np.sin(phi) * 0)
                    py = y + r_tube * (np.cos(phi) * ny - np.sin(phi) * 0)
                    pz = z + r_tube * np.sin(phi)
                    
                    vertices.append([px, py, pz])
        
        # 碱基对连接
        connector_idx = len(vertices)
        n_connectors = int(config.helix_turns * 2)
        
        for i in range(n_connectors):
            t = (i + 0.5) / n_connectors
            theta = 2 * np.pi * config.helix_turns * t
            
            z = t * config.helix_pitch * config.helix_turns
            
            # 两个连接点
            x1 = config.helix_radius * np.cos(theta)
            y1 = config.helix_radius * np.sin(theta)
            x2 = config.helix_radius * np.cos(theta + np.pi)
            y2 = config.helix_radius * np.sin(theta + np.pi)
            
            # 连接管道
            for j in range(n_circle):
                s = j / n_circle
                x = x1 + s * (x2 - x1)
                y = y1 + s * (y2 - y1)
                
                # 添加圆柱截面
                for k in range(n_circle):
                    phi = 2 * np.pi * k / n_circle
                    # 简化：直接添加点
                    pass
        
        self._vertices = np.array(vertices) * config.scale
        self._faces = np.array(faces) if faces else np.array([])
        
        return {
            'vertices': self._vertices,
            'faces': self._faces,
            'type': 'helical_dna'
        }
    
    def generate_cellular_trabecular(self) -> Dict:
        """
        生成骨小梁细胞结构
        
        特征:
        - 不规则孔隙网络
        - 各向异性结构
        - 梯度密度
        
        Returns:
            几何数据
        """
        config = self.config
        vertices = []
        edges = []
        
        # 使用随机分布的节点
        np.random.seed(42)  # 可重复性
        
        n_cells = int(config.resolution ** 3 * config.porosity)
        
        # 生成节点
        for i in range(n_cells):
            x = np.random.uniform(-1, 1) * config.scale
            y = np.random.uniform(-1, 1) * config.scale
            z = np.random.uniform(-1, 1) * config.scale
            
            # 添加扰动
            x += np.random.normal(0, config.cell_variation)
            y += np.random.normal(0, config.cell_variation)
            z += np.random.normal(0, config.cell_variation)
            
            vertices.append([x, y, z])
        
        # 基于距离创建连接
        vertices = np.array(vertices)
        n_nodes = len(vertices)
        
        for i in range(n_nodes):
            # 找到最近的几个节点
            distances = np.linalg.norm(vertices - vertices[i], axis=1)
            distances[i] = np.inf  # 排除自身
            
            # 连接到最近的k个节点
            k = 4  # 连接数
            nearest = np.argsort(distances)[:k]
            
            for j in nearest:
                if distances[j] < config.cell_size * 2:
                    edges.append([i, j])
        
        # 移除重复边
        edges = np.array(edges)
        edges = np.sort(edges, axis=1)
        edges = np.unique(edges, axis=0)
        
        self._vertices = vertices
        # 注意：这里返回的是节点和边，不是完整的网格面
        # 完整的网格需要管状几何处理
        
        return {
            'vertices': vertices,
            'edges': edges,
            'type': 'cellular_trabecular'
        }
    
    def generate_layered_nacre(self) -> Dict:
        """
        生成珍珠层结构
        
        特征:
        - 砖-灰浆排列
        - 阶梯式层叠
        - 有机-无机交替
        
        Returns:
            几何数据
        """
        config = self.config
        vertices = []
        faces = []
        
        n_bricks_x = int(config.resolution * config.brick_aspect_ratio)
        n_bricks_y = config.resolution
        n_layers = config.layer_count
        
        brick_length = config.scale / n_bricks_x
        brick_width = config.scale / n_bricks_y
        brick_height = config.layer_thickness * config.scale
        
        vertex_idx = 0
        
        for layer in range(n_layers):
            # 每层偏移（交错排列）
            offset_x = 0.5 * brick_length if layer % 2 == 1 else 0
            
            for i in range(n_bricks_x):
                for j in range(n_bricks_y):
                    # 砖块位置
                    x_min = i * brick_length + offset_x - config.scale / 2
                    x_max = x_min + brick_length * 0.95  # 间隙
                    y_min = j * brick_width - config.scale / 2
                    y_max = y_min + brick_width * 0.95
                    z_min = layer * brick_height
                    z_max = z_min + brick_height * 0.9  # 有机层间隙
                    
                    # 8个顶点
                    v_start = vertex_idx
                    vertices.extend([
                        [x_min, y_min, z_min],
                        [x_max, y_min, z_min],
                        [x_max, y_max, z_min],
                        [x_min, y_max, z_min],
                        [x_min, y_min, z_max],
                        [x_max, y_min, z_max],
                        [x_max, y_max, z_max],
                        [x_min, y_max, z_max]
                    ])
                    vertex_idx += 8
                    
                    # 6个面
                    faces.extend([
                        [v_start, v_start+1, v_start+2, v_start+3],  # 底面
                        [v_start+4, v_start+5, v_start+6, v_start+7],  # 顶面
                        [v_start, v_start+1, v_start+5, v_start+4],  # 前面
                        [v_start+2, v_start+3, v_start+7, v_start+6],  # 后面
                        [v_start, v_start+3, v_start+7, v_start+4],  # 左面
                        [v_start+1, v_start+2, v_start+6, v_start+5]   # 右面
                    ])
        
        self._vertices = np.array(vertices)
        self._faces = np.array(faces)
        
        return {
            'vertices': self._vertices,
            'faces': self._faces,
            'type': 'layered_nacre'
        }
    
    def generate_hybrid_bone(self) -> Dict:
        """
        生成骨骼混合结构
        
        特征:
        - 外部皮质层（致密）
        - 内部松质骨（小梁）
        - 髓腔
        
        Returns:
            几何数据
        """
        config = self.config
        vertices = []
        faces = []
        
        n_segments = config.resolution
        n_circle = 24
        
        # 尺寸参数
        outer_radius = config.scale * 0.5
        inner_radius = outer_radius * 0.7
        marrow_radius = inner_radius * 0.4
        length = config.tube_length * config.scale
        
        # 外层皮质骨（致密层）
        for i in range(n_segments):
            t = i / (n_segments - 1)
            z = t * length
            
            for j in range(n_circle):
                theta = 2 * np.pi * j / n_circle
                x = outer_radius * np.cos(theta)
                y = outer_radius * np.sin(theta)
                vertices.append([x, y, z])
        
        # 内层松质骨界面
        offset = n_segments * n_circle
        for i in range(n_segments):
            t = i / (n_segments - 1)
            z = t * length
            
            for j in range(n_circle):
                theta = 2 * np.pi * j / n_circle
                x = inner_radius * np.cos(theta)
                y = inner_radius * np.sin(theta)
                vertices.append([x, y, z])
        
        # 皮质层表面
        for i in range(n_segments - 1):
            for j in range(n_circle):
                j_next = (j + 1) % n_circle
                v0 = i * n_circle + j
                v1 = i * n_circle + j_next
                v2 = (i + 1) * n_circle + j_next
                v3 = (i + 1) * n_circle + j
                
                # 外表面
                faces.append([v0, v1, v2, v3])
                
                # 内表面
                v4 = offset + v0
                v5 = offset + v1
                v6 = offset + v2
                v7 = offset + v3
                faces.append([v4, v5, v6, v7])
        
        self._vertices = np.array(vertices)
        self._faces = np.array(faces)
        
        return {
            'vertices': self._vertices,
            'faces': self._faces,
            'type': 'hybrid_bone',
            'outer_radius': outer_radius,
            'inner_radius': inner_radius,
            'marrow_radius': marrow_radius
        }
    
    def generate_cellular_voronoi(self) -> Dict:
        """
        生成Voronoi细胞结构
        
        特征:
        - 多边形细胞
        - 自然分隔壁
        - 可控孔隙率
        
        Returns:
            几何数据
        """
        config = self.config
        
        # 生成随机种子点
        np.random.seed(42)
        n_seeds = int(config.resolution ** 2 * config.porosity)
        
        seeds = np.random.uniform(
            -config.scale / 2, 
            config.scale / 2, 
            size=(n_seeds, 3)
        )
        
        # 简化的Voronoi表示
        # 完整实现需要scipy.spatial.Voronoi
        vertices = seeds
        
        # 基于距离创建边
        edges = []
        for i in range(n_seeds):
            distances = np.linalg.norm(seeds - seeds[i], axis=1)
            distances[i] = np.inf
            nearest = np.argsort(distances)[:6]  # 平均连接数
            
            for j in nearest:
                if distances[j] < config.cell_size * 1.5:
                    edges.append([i, j])
        
        edges = np.array(edges)
        edges = np.sort(edges, axis=1)
        edges = np.unique(edges, axis=0)
        
        self._vertices = vertices
        
        return {
            'vertices': vertices,
            'edges': edges,
            'type': 'cellular_voronoi'
        }
    
    def generate(self, structure_type: Optional[BIO_STRUCTURE_TYPE] = None) -> Dict:
        """
        根据类型生成生物结构
        
        Args:
            structure_type: 结构类型，默认使用配置中的类型
            
        Returns:
            几何数据字典
        """
        if structure_type is None:
            structure_type = self.config.structure_type
        
        generators = {
            BIO_STRUCTURE_TYPE.TUBULAR_VASCULAR: self.generate_tubular_vascular,
            BIO_STRUCTURE_TYPE.HELICAL_DNA: self.generate_helical_dna,
            BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR: self.generate_cellular_trabecular,
            BIO_STRUCTURE_TYPE.LAYERED_NACRE: self.generate_layered_nacre,
            BIO_STRUCTURE_TYPE.HYBRID_BONE: self.generate_hybrid_bone,
            BIO_STRUCTURE_TYPE.CELLULAR_VORONOI: self.generate_cellular_voronoi,
        }
        
        generator = generators.get(structure_type)
        if generator is None:
            raise ValueError(f"Unsupported structure type: {structure_type}")
        
        result = generator()
        result['structure_type'] = structure_type.value
        
        return result
    
    def get_metadata(self, structure_type: Optional[BIO_STRUCTURE_TYPE] = None) -> Dict:
        """获取元数据"""
        if structure_type is None:
            structure_type = self.config.structure_type
        
        return {
            'type': 'BioStructure',
            'structure_type': structure_type.value,
            'scale': self.config.scale,
            'resolution': self.config.resolution,
        }


# 自然语言到生物结构的映射
BIO_STRUCTURE_DESCRIPTIONS = {
    BIO_STRUCTURE_TYPE.TUBULAR_VASCULAR: "血管状分支管状结构，具有渐变直径和分支网络",
    BIO_STRUCTURE_TYPE.TUBULAR_HONEYCOMB: "管状蜂窝结构，管道呈蜂窝状排列",
    BIO_STRUCTURE_TYPE.TUBULAR_BRANCHING: "分支管状结构，模拟气管或支气管网络",
    BIO_STRUCTURE_TYPE.HELICAL_DNA: "DNA双螺旋结构，具有两条螺旋主链和横向连接",
    BIO_STRUCTURE_TYPE.HELICAL_SHELL: "蜗牛壳螺旋结构，对数螺旋生长模式",
    BIO_STRUCTURE_TYPE.HELICAL_FIBER: "螺旋纤维结构，模拟肌肉或胶原纤维",
    BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR: "骨小梁结构，不规则孔隙网络，各向异性",
    BIO_STRUCTURE_TYPE.CELLULAR_HONEYCOMB: "蜂窝结构，规则六边形孔隙",
    BIO_STRUCTURE_TYPE.CELLULAR_VORONOI: "Voronoi细胞结构，自然多边形分区",
    BIO_STRUCTURE_TYPE.CELLULAR_FOAM: "泡沫结构，开孔或闭孔泡沫",
    BIO_STRUCTURE_TYPE.LAYERED_NACRE: "珍珠层结构，砖-灰浆阶梯式层叠",
    BIO_STRUCTURE_TYPE.LAYERED_WOOD: "木头细胞结构，年轮层状排列",
    BIO_STRUCTURE_TYPE.LAYERED_SCALES: "鳞片结构，重叠片状排列",
    BIO_STRUCTURE_TYPE.HYBRID_BONE: "骨骼结构，皮质骨包裹松质骨",
    BIO_STRUCTURE_TYPE.HYBRID_SHELL: "贝壳结构，多层复合材料",
    BIO_STRUCTURE_TYPE.HYBRID_SPONGE: "海绵结构，多孔网络",
}


def get_bio_structure_from_description(description: str) -> Optional[BIO_STRUCTURE_TYPE]:
    """
    从自然语言描述推断生物结构类型
    
    Args:
        description: 自然语言描述
        
    Returns:
        匹配的结构类型，如果没有匹配则返回None
    """
    description = description.lower()
    
    # 关键词映射
    keyword_map = {
        '血管': BIO_STRUCTURE_TYPE.TUBULAR_VASCULAR,
        'vascular': BIO_STRUCTURE_TYPE.TUBULAR_VASCULAR,
        '管道': BIO_STRUCTURE_TYPE.TUBULAR_VASCULAR,
        'dna': BIO_STRUCTURE_TYPE.HELICAL_DNA,
        '双螺旋': BIO_STRUCTURE_TYPE.HELICAL_DNA,
        '螺旋': BIO_STRUCTURE_TYPE.HELICAL_DNA,
        'helix': BIO_STRUCTURE_TYPE.HELICAL_DNA,
        '骨小梁': BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR,
        'trabecular': BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR,
        '蜂窝': BIO_STRUCTURE_TYPE.CELLULAR_HONEYCOMB,
        'honeycomb': BIO_STRUCTURE_TYPE.CELLULAR_HONEYCOMB,
        '珍珠': BIO_STRUCTURE_TYPE.LAYERED_NACRE,
        'nacre': BIO_STRUCTURE_TYPE.LAYERED_NACRE,
        '骨骼': BIO_STRUCTURE_TYPE.HYBRID_BONE,
        'bone': BIO_STRUCTURE_TYPE.HYBRID_BONE,
        'voronoi': BIO_STRUCTURE_TYPE.CELLULAR_VORONOI,
        '泡沫': BIO_STRUCTURE_TYPE.CELLULAR_FOAM,
        'foam': BIO_STRUCTURE_TYPE.CELLULAR_FOAM,
        '木': BIO_STRUCTURE_TYPE.LAYERED_WOOD,
        'wood': BIO_STRUCTURE_TYPE.LAYERED_WOOD,
        '贝壳': BIO_STRUCTURE_TYPE.HYBRID_SHELL,
        'shell': BIO_STRUCTURE_TYPE.HYBRID_SHELL,
        '海绵': BIO_STRUCTURE_TYPE.HYBRID_SPONGE,
        'sponge': BIO_STRUCTURE_TYPE.HYBRID_SPONGE,
    }
    
    for keyword, structure_type in keyword_map.items():
        if keyword in description:
            return structure_type
    
    return None
