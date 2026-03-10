"""
支撑晶格和几何晶格生成器

实现:
- StrutLattice: 基于支柱的晶格 (BCC, FCC, Octet等)
- GeometricLattice: 几何形状晶格 (Icosahedral, Boxframe等)
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
from enum import Enum
import math


class STRUT_TYPE(Enum):
    """支柱晶格类型"""
    BCC = "bcc"  # 体心立方
    FCC = "fcc"  # 面心立方
    OCTET = "octet"  # 八重结构
    BCCUBIC = "bccubic"  # BCC立方梁
    SIMPLE_CUBIC = "simple_cubic"
    DIAMOND_LATTICE = "diamond"
    KAGOME = "kagome"


class GEOMETRIC_TYPE(Enum):
    """几何晶格类型"""
    ICOSAHEDRAL = "icosahedral"
    BOXFRAME = "boxframe"
    TETRAHEDRAL = "tetrahedral"
    DODECAHEDRAL = "dodecahedral"
    OCTAHEDRAL = "octahedral"


@dataclass
class LatticeConfig:
    """晶格配置参数"""
    cell_size: Union[float, Tuple[float, float, float]] = 1.0
    repeat_cell: Union[int, Tuple[int, int, int]] = 1
    strut_radius: float = 0.05
    node_radius: Optional[float] = None  # 默认为strut_radius的1.2倍
    resolution: int = 16


class StrutLattice:
    """
    支柱晶格生成器
    
    支持多种支柱连接模式，可生成精确的CAD几何
    """
    
    def __init__(self, config: Optional[LatticeConfig] = None):
        self.config = config or LatticeConfig()
        self._validate_config()
        
        self._nodes = None
        self._struts = None
    
    def _validate_config(self):
        """验证配置"""
        if isinstance(self.config.cell_size, (int, float)):
            self.config.cell_size = (self.config.cell_size,) * 3
        if isinstance(self.config.repeat_cell, int):
            self.config.repeat_cell = (self.config.repeat_cell,) * 3
        if self.config.node_radius is None:
            self.config.node_radius = self.config.strut_radius * 1.2
    
    def generate_bcc(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成体心立方(BCC)晶格
        
        BCC结构: 角节点 + 体心节点，每个角节点连接到体心
        
        Returns:
            (nodes, struts): 节点坐标和支柱连接
        """
        nodes = []
        struts = []
        
        cell_size = self.config.cell_size
        repeat = self.config.repeat_cell
        
        node_index = 0
        
        for i in range(repeat[0] + 1):
            for j in range(repeat[1] + 1):
                for k in range(repeat[2] + 1):
                    # 角节点
                    corner_node = np.array([
                        i * cell_size[0],
                        j * cell_size[1],
                        k * cell_size[2]
                    ])
                    nodes.append(corner_node)
                    corner_idx = node_index
                    node_index += 1
                    
                    # 体心节点 (不超出边界)
                    if i < repeat[0] and j < repeat[1] and k < repeat[2]:
                        center_node = np.array([
                            (i + 0.5) * cell_size[0],
                            (j + 0.5) * cell_size[1],
                            (k + 0.5) * cell_size[2]
                        ])
                        nodes.append(center_node)
                        center_idx = node_index
                        node_index += 1
                        
                        # 连接到8个角节点
                        for di in [0, 1]:
                            for dj in [0, 1]:
                                for dk in [0, 1]:
                                    neighbor_idx = (corner_idx + 
                                                   di * (repeat[1] + 1) * (repeat[2] + 1) +
                                                   dj * (repeat[2] + 1) + dk)
                                    if neighbor_idx < len(nodes) - 1:
                                        struts.append([center_idx, neighbor_idx])
        
        self._nodes = np.array(nodes)
        self._struts = np.array(struts)
        
        return self._nodes, self._struts
    
    def generate_fcc(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成面心立方(FCC)晶格
        
        FCC结构: 角节点 + 面心节点
        
        Returns:
            (nodes, struts): 节点坐标和支柱连接
        """
        nodes = []
        struts = []
        
        cell_size = self.config.cell_size
        repeat = self.config.repeat_cell
        
        node_map = {}  # 用于跟踪已创建的节点
        node_index = 0
        
        # 生成所有节点
        for i in range(repeat[0] + 1):
            for j in range(repeat[1] + 1):
                for k in range(repeat[2] + 1):
                    # 角节点
                    pos = (i * cell_size[0], j * cell_size[1], k * cell_size[2])
                    nodes.append(np.array(pos))
                    node_map[('corner', i, j, k)] = node_index
                    node_index += 1
                    
                    # 面心节点
                    if i < repeat[0] and j < repeat[1] and k < repeat[2]:
                        # X方向面心
                        nodes.append(np.array([
                            (i + 0.5) * cell_size[0],
                            j * cell_size[1],
                            k * cell_size[2]
                        ]))
                        node_map[('face_x', i, j, k)] = node_index
                        node_index += 1
                        
                        # Y方向面心
                        nodes.append(np.array([
                            i * cell_size[0],
                            (j + 0.5) * cell_size[1],
                            k * cell_size[2]
                        ]))
                        node_map[('face_y', i, j, k)] = node_index
                        node_index += 1
                        
                        # Z方向面心
                        nodes.append(np.array([
                            i * cell_size[0],
                            j * cell_size[1],
                            (k + 0.5) * cell_size[2]
                        ]))
                        node_map[('face_z', i, j, k)] = node_index
                        node_index += 1
        
        # 生成连接
        for i in range(repeat[0]):
            for j in range(repeat[1]):
                for k in range(repeat[2]):
                    corner = node_map[('corner', i, j, k)]
                    face_x = node_map[('face_x', i, j, k)]
                    face_y = node_map[('face_y', i, j, k)]
                    face_z = node_map[('face_z', i, j, k)]
                    
                    # 角节点到相邻面心
                    struts.append([corner, face_x])
                    struts.append([corner, face_y])
                    struts.append([corner, face_z])
                    
                    # 面心之间的连接
                    struts.append([face_x, face_y])
                    struts.append([face_y, face_z])
                    struts.append([face_z, face_x])
        
        self._nodes = np.array(nodes)
        self._struts = np.array(struts)
        
        return self._nodes, self._struts
    
    def generate_octet(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成八重(Octet)晶格
        
        Octet truss: 高强度轻质结构
        
        Returns:
            (nodes, struts): 节点坐标和支柱连接
        """
        nodes = []
        struts = []
        
        cell_size = self.config.cell_size
        repeat = self.config.repeat_cell
        
        node_index = 0
        node_map = {}
        
        for i in range(repeat[0] + 1):
            for j in range(repeat[1] + 1):
                for k in range(repeat[2] + 1):
                    # 顶点
                    pos = np.array([
                        i * cell_size[0],
                        j * cell_size[1],
                        k * cell_size[2]
                    ])
                    nodes.append(pos)
                    node_map[(i, j, k)] = node_index
                    node_index += 1
                    
                    # 单元中心点 (octet节点)
                    if i < repeat[0] and j < repeat[1] and k < repeat[2]:
                        center = np.array([
                            (i + 0.5) * cell_size[0],
                            (j + 0.5) * cell_size[1],
                            (k + 0.5) * cell_size[2]
                        ])
                        nodes.append(center)
                        center_idx = node_index
                        node_map[('center', i, j, k)] = node_index
                        node_index += 1
                        
                        # 连接到8个顶点
                        for di in [0, 1]:
                            for dj in [0, 1]:
                                for dk in [0, 1]:
                                    vertex_idx = node_map.get((i + di, j + dj, k + dk))
                                    if vertex_idx is not None:
                                        struts.append([center_idx, vertex_idx])
                        
                        # 连接到相邻中心点
                        for axis, delta in [(0, 1), (1, 0), (2, 0)]:
                            neighbor_center = node_map.get(('center', i + delta, j + (1-delta), k))
                            if neighbor_center is not None and neighbor_center < center_idx:
                                struts.append([center_idx, neighbor_center])
        
        self._nodes = np.array(nodes)
        self._struts = np.array(struts)
        
        return self._nodes, self._struts
    
    def generate_simple_cubic(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成简单立方晶格
        
        Returns:
            (nodes, struts): 节点坐标和支柱连接
        """
        nodes = []
        struts = []
        
        cell_size = self.config.cell_size
        repeat = self.config.repeat_cell
        
        node_index = 0
        node_map = {}
        
        # 创建节点
        for i in range(repeat[0] + 1):
            for j in range(repeat[1] + 1):
                for k in range(repeat[2] + 1):
                    nodes.append(np.array([
                        i * cell_size[0],
                        j * cell_size[1],
                        k * cell_size[2]
                    ]))
                    node_map[(i, j, k)] = node_index
                    node_index += 1
        
        # 创建连接
        for i in range(repeat[0] + 1):
            for j in range(repeat[1] + 1):
                for k in range(repeat[2] + 1):
                    current = node_map[(i, j, k)]
                    
                    # X方向连接
                    if i < repeat[0]:
                        neighbor = node_map[(i + 1, j, k)]
                        struts.append([current, neighbor])
                    
                    # Y方向连接
                    if j < repeat[1]:
                        neighbor = node_map[(i, j + 1, k)]
                        struts.append([current, neighbor])
                    
                    # Z方向连接
                    if k < repeat[2]:
                        neighbor = node_map[(i, j, k + 1)]
                        struts.append([current, neighbor])
        
        self._nodes = np.array(nodes)
        self._struts = np.array(struts)
        
        return self._nodes, self._struts
    
    def generate(self, strut_type: STRUT_TYPE) -> Tuple[np.ndarray, np.ndarray]:
        """
        根据类型生成晶格
        
        Args:
            strut_type: 支柱类型
            
        Returns:
            (nodes, struts): 节点和支柱
        """
        generators = {
            STRUT_TYPE.BCC: self.generate_bcc,
            STRUT_TYPE.FCC: self.generate_fcc,
            STRUT_TYPE.OCTET: self.generate_octet,
            STRUT_TYPE.SIMPLE_CUBIC: self.generate_simple_cubic,
        }
        
        generator = generators.get(strut_type)
        if generator is None:
            raise ValueError(f"Unsupported strut type: {strut_type}")
        
        return generator()
    
    def get_mesh(self, 
                 nodes: Optional[np.ndarray] = None,
                 struts: Optional[np.ndarray] = None) -> Dict:
        """
        生成网格表示
        
        为每个支柱生成圆柱体网格
        
        Args:
            nodes: 节点坐标
            struts: 支柱连接
            
        Returns:
            网格数据字典
        """
        if nodes is None:
            nodes = self._nodes
        if struts is None:
            struts = self._struts
        
        if nodes is None or struts is None:
            raise ValueError("No lattice data. Call generate() first.")
        
        # 这里返回简化表示，实际网格生成需要更复杂的几何处理
        return {
            'nodes': nodes,
            'struts': struts,
            'strut_radius': self.config.strut_radius,
            'node_radius': self.config.node_radius,
        }
    
    def get_metadata(self, strut_type: STRUT_TYPE) -> Dict:
        """获取元数据"""
        return {
            'type': 'StrutLattice',
            'strut_type': strut_type.value,
            'cell_size': self.config.cell_size,
            'repeat_cell': self.config.repeat_cell,
            'strut_radius': self.config.strut_radius,
            'node_radius': self.config.node_radius,
        }


class GeometricLattice:
    """
    几何形状晶格生成器
    
    基于正多面体的晶格结构
    """
    
    def __init__(self, config: Optional[LatticeConfig] = None):
        self.config = config or LatticeConfig()
        self._validate_config()
    
    def _validate_config(self):
        if isinstance(self.config.cell_size, (int, float)):
            self.config.cell_size = (self.config.cell_size,) * 3
        if isinstance(self.config.repeat_cell, int):
            self.config.repeat_cell = (self.config.repeat_cell,) * 3
    
    def generate_icosahedral(self) -> Dict:
        """
        生成二十面体晶格单元
        
        Returns:
            几何数据字典
        """
        # 二十面体顶点
        phi = (1 + np.sqrt(5)) / 2  # 黄金比例
        
        vertices = np.array([
            [0, 1, phi], [0, -1, phi], [0, 1, -phi], [0, -1, -phi],
            [1, phi, 0], [-1, phi, 0], [1, -phi, 0], [-1, -phi, 0],
            [phi, 0, 1], [-phi, 0, 1], [phi, 0, -1], [-phi, 0, -1]
        ])
        
        # 归一化
        vertices = vertices / np.linalg.norm(vertices[0])
        
        # 缩放到单元尺寸
        scale = self.config.cell_size[0] / 2
        vertices = vertices * scale
        
        # 二十面体面 (三角形)
        faces = [
            [0, 1, 8], [0, 8, 4], [0, 4, 5], [0, 5, 9], [0, 9, 1],
            [1, 6, 8], [8, 6, 10], [8, 10, 4], [4, 10, 2], [4, 2, 5],
            [5, 2, 11], [5, 11, 9], [9, 11, 7], [9, 7, 1], [1, 7, 6],
            [3, 6, 7], [3, 7, 11], [3, 11, 2], [3, 2, 10], [3, 10, 6]
        ]
        
        return {
            'vertices': vertices,
            'faces': np.array(faces),
            'type': 'icosahedral'
        }
    
    def generate_tetrahedral(self) -> Dict:
        """
        生成四面体晶格单元
        
        Returns:
            几何数据字典
        """
        scale = self.config.cell_size[0] / 2
        
        vertices = np.array([
            [1, 1, 1],
            [1, -1, -1],
            [-1, 1, -1],
            [-1, -1, 1]
        ]) * scale / np.sqrt(3)
        
        faces = np.array([
            [0, 1, 2],
            [0, 2, 3],
            [0, 3, 1],
            [1, 3, 2]
        ])
        
        return {
            'vertices': vertices,
            'faces': faces,
            'type': 'tetrahedral'
        }
    
    def generate_octahedral(self) -> Dict:
        """
        生成八面体晶格单元
        
        Returns:
            几何数据字典
        """
        scale = self.config.cell_size[0] / 2
        
        vertices = np.array([
            [1, 0, 0], [-1, 0, 0],
            [0, 1, 0], [0, -1, 0],
            [0, 0, 1], [0, 0, -1]
        ]) * scale
        
        faces = np.array([
            [0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2],
            [1, 4, 2], [1, 3, 4], [1, 5, 3], [1, 2, 5]
        ])
        
        return {
            'vertices': vertices,
            'faces': faces,
            'type': 'octahedral'
        }
    
    def generate_dodecahedral(self) -> Dict:
        """
        生成十二面体晶格单元
        
        Returns:
            几何数据字典
        """
        phi = (1 + np.sqrt(5)) / 2
        inv_phi = 1 / phi
        scale = self.config.cell_size[0] / 2
        
        vertices = np.array([
            # 立方体顶点
            [1, 1, 1], [1, 1, -1], [1, -1, 1], [1, -1, -1],
            [-1, 1, 1], [-1, 1, -1], [-1, -1, 1], [-1, -1, -1],
            # 矩形面上的点
            [0, phi, inv_phi], [0, phi, -inv_phi], [0, -phi, inv_phi], [0, -phi, -inv_phi],
            [inv_phi, 0, phi], [-inv_phi, 0, phi], [inv_phi, 0, -phi], [-inv_phi, 0, -phi],
            [phi, inv_phi, 0], [phi, -inv_phi, 0], [-phi, inv_phi, 0], [-phi, -inv_phi, 0]
        ]) * scale / np.sqrt(3)
        
        faces = [
            [0, 8, 9, 1, 16], [0, 12, 2, 10, 8], [0, 16, 17, 3, 12],
            [1, 9, 5, 15, 14], [1, 14, 3, 17, 16], [2, 12, 13, 6, 10],
            [2, 17, 3, 14, 15], [4, 8, 10, 6, 18], [4, 18, 19, 7, 11],
            [4, 11, 5, 9, 8], [5, 11, 7, 19, 15], [6, 13, 7, 19, 18]
        ]
        
        return {
            'vertices': vertices,
            'faces': np.array(faces),
            'type': 'dodecahedral'
        }
    
    def generate_boxframe(self) -> Dict:
        """
        生成框架盒子晶格单元
        
        Returns:
            几何数据字典
        """
        cell_size = self.config.cell_size
        
        # 8个顶点
        vertices = np.array([
            [0, 0, 0], [cell_size[0], 0, 0],
            [cell_size[0], cell_size[1], 0], [0, cell_size[1], 0],
            [0, 0, cell_size[2]], [cell_size[0], 0, cell_size[2]],
            [cell_size[0], cell_size[1], cell_size[2]], [0, cell_size[1], cell_size[2]]
        ])
        
        # 12条边
        edges = [
            [0, 1], [1, 2], [2, 3], [3, 0],  # 底面
            [4, 5], [5, 6], [6, 7], [7, 4],  # 顶面
            [0, 4], [1, 5], [2, 6], [3, 7]   # 垂直边
        ]
        
        return {
            'vertices': vertices,
            'edges': np.array(edges),
            'type': 'boxframe'
        }
    
    def generate(self, geo_type: GEOMETRIC_TYPE) -> Dict:
        """
        根据类型生成几何晶格
        
        Args:
            geo_type: 几何类型
            
        Returns:
            几何数据
        """
        generators = {
            GEOMETRIC_TYPE.ICOSAHEDRAL: self.generate_icosahedral,
            GEOMETRIC_TYPE.TETRAHEDRAL: self.generate_tetrahedral,
            GEOMETRIC_TYPE.OCTAHEDRAL: self.generate_octahedral,
            GEOMETRIC_TYPE.DODECAHEDRAL: self.generate_dodecahedral,
            GEOMETRIC_TYPE.BOXFRAME: self.generate_boxframe,
        }
        
        generator = generators.get(geo_type)
        if generator is None:
            raise ValueError(f"Unsupported geometric type: {geo_type}")
        
        return generator()
    
    def get_metadata(self, geo_type: GEOMETRIC_TYPE) -> Dict:
        """获取元数据"""
        return {
            'type': 'GeometricLattice',
            'geometric_type': geo_type.value,
            'cell_size': self.config.cell_size,
            'repeat_cell': self.config.repeat_cell,
        }
