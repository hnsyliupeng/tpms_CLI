"""
布尔运算引擎

使用CadQuery/OCCT内核实现精确布尔运算:
- Union: 并集
- Intersection: 交集  
- Difference: 差集
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
from enum import Enum
import warnings


class BOOLEAN_OPERATION(Enum):
    """布尔运算类型"""
    UNION = "union"
    INTERSECTION = "intersection"
    DIFFERENCE = "difference"


class BooleanEngine:
    """
    布尔运算引擎
    
    支持多种后端:
    - CadQuery (推荐): 基于OCCT的精确布尔运算
    - PyVista: 基于VTK的网格布尔运算
    - Trimesh: 基于三角网格的布尔运算
    """
    
    def __init__(self, backend: str = "trimesh"):
        """
        初始化布尔引擎
        
        Args:
            backend: 后端类型 ("cadquery", "pyvista", "trimesh")
        """
        self.backend = backend
        self._check_backend()
    
    def _check_backend(self):
        """检查后端是否可用"""
        if self.backend == "cadquery":
            try:
                import cadquery
                self._cadquery_available = True
            except ImportError:
                warnings.warn("CadQuery not available, falling back to trimesh")
                self.backend = "trimesh"
                self._cadquery_available = False
        elif self.backend == "pyvista":
            try:
                import pyvista
                self._pyvista_available = True
            except ImportError:
                warnings.warn("PyVista not available, falling back to trimesh")
                self.backend = "trimesh"
                self._pyvista_available = False
        
        if self.backend == "trimesh":
            try:
                import trimesh
                self._trimesh_available = True
            except ImportError:
                warnings.warn("Trimesh not available, boolean operations may fail")
                self._trimesh_available = False
    
    def boolean_union(self, 
                      mesh1: Dict, 
                      mesh2: Dict) -> Dict:
        """
        布尔并集
        
        Args:
            mesh1: 第一个网格 {'vertices': ..., 'faces': ...}
            mesh2: 第二个网格
            
        Returns:
            合并后的网格
        """
        if self.backend == "trimesh" and self._trimesh_available:
            return self._trimesh_boolean(mesh1, mesh2, "union")
        elif self.backend == "pyvista" and self._pyvista_available:
            return self._pyvista_boolean(mesh1, mesh2, "union")
        else:
            return self._simple_merge(mesh1, mesh2)
    
    def boolean_intersection(self,
                            mesh1: Dict,
                            mesh2: Dict) -> Dict:
        """
        布尔交集
        
        Args:
            mesh1: 第一个网格
            mesh2: 第二个网格
            
        Returns:
            交集网格
        """
        if self.backend == "trimesh" and self._trimesh_available:
            return self._trimesh_boolean(mesh1, mesh2, "intersection")
        elif self.backend == "pyvista" and self._pyvista_available:
            return self._pyvista_boolean(mesh1, mesh2, "intersection")
        else:
            warnings.warn("Boolean intersection requires trimesh or pyvista")
            return mesh1
    
    def boolean_difference(self,
                          mesh1: Dict,
                          mesh2: Dict) -> Dict:
        """
        布尔差集
        
        Args:
            mesh1: 被减网格
            mesh2: 减去网格
            
        Returns:
            差集网格
        """
        if self.backend == "trimesh" and self._trimesh_available:
            return self._trimesh_boolean(mesh1, mesh2, "difference")
        elif self.backend == "pyvista" and self._pyvista_available:
            return self._pyvista_boolean(mesh1, mesh2, "difference")
        else:
            warnings.warn("Boolean difference requires trimesh or pyvista")
            return mesh1
    
    def _trimesh_boolean(self, 
                         mesh1: Dict, 
                         mesh2: Dict,
                         operation: str) -> Dict:
        """使用Trimesh进行布尔运算"""
        import trimesh
        
        # 创建Trimesh对象
        m1 = trimesh.Trimesh(vertices=mesh1['vertices'], faces=mesh1['faces'])
        m2 = trimesh.Trimesh(vertices=mesh2['vertices'], faces=mesh2['faces'])
        
        # 执行布尔运算
        if operation == "union":
            result = trimesh.boolean.union([m1, m2])
        elif operation == "intersection":
            result = trimesh.boolean.intersection([m1, m2])
        elif operation == "difference":
            result = trimesh.boolean.difference(m1, m2)
        else:
            raise ValueError(f"Unknown operation: {operation}")
        
        return {
            'vertices': result.vertices,
            'faces': result.faces
        }
    
    def _pyvista_boolean(self,
                         mesh1: Dict,
                         mesh2: Dict,
                         operation: str) -> Dict:
        """使用PyVista进行布尔运算"""
        import pyvista as pv
        
        # 创建PyVista网格
        m1 = pv.PolyData(mesh1['vertices'], self._faces_to_pv(mesh1['faces']))
        m2 = pv.PolyData(mesh2['vertices'], self._faces_to_pv(mesh2['faces']))
        
        # 执行布尔运算
        if operation == "union":
            result = m1.boolean_union(m2)
        elif operation == "intersection":
            result = m1.boolean_intersection(m2)
        elif operation == "difference":
            result = m1.boolean_difference(m2)
        else:
            raise ValueError(f"Unknown operation: {operation}")
        
        return {
            'vertices': result.points,
            'faces': result.faces.reshape(-1, 4)[:, 1:4]
        }
    
    def _faces_to_pv(self, faces: np.ndarray) -> np.ndarray:
        """将面数组转换为PyVista格式"""
        # PyVista需要 [n_points, i0, i1, i2, ...] 格式
        n_faces = len(faces)
        pv_faces = np.zeros((n_faces, 4), dtype=np.int32)
        pv_faces[:, 0] = 3  # 三角形
        pv_faces[:, 1:] = faces
        return pv_faces.flatten()
    
    def _simple_merge(self, mesh1: Dict, mesh2: Dict) -> Dict:
        """简单合并网格（非布尔运算）"""
        # 合并顶点
        vertices = np.vstack([mesh1['vertices'], mesh2['vertices']])
        
        # 偏移面索引
        offset = len(mesh1['vertices'])
        faces2 = mesh2['faces'] + offset
        
        # 合并面
        faces = np.vstack([mesh1['faces'], faces2])
        
        return {
            'vertices': vertices,
            'faces': faces
        }
    
    def lattice_in_boundary(self,
                           lattice_mesh: Dict,
                           boundary_mesh: Dict) -> Dict:
        """
        将晶格限制在边界内
        
        Args:
            lattice_mesh: 晶格网格
            boundary_mesh: 边界网格
            
        Returns:
            裁剪后的晶格网格
        """
        return self.boolean_intersection(lattice_mesh, boundary_mesh)
    
    def combine_lattices(self,
                        lattices: List[Dict],
                        blend_fields: Optional[List[np.ndarray]] = None) -> Dict:
        """
        合并多个晶格
        
        Args:
            lattices: 晶格网格列表
            blend_fields: 可选的混合场列表
            
        Returns:
            合并后的网格
        """
        if len(lattices) == 0:
            raise ValueError("No lattices to combine")
        
        result = lattices[0]
        for i in range(1, len(lattices)):
            result = self.boolean_union(result, lattices[i])
        
        return result


class CadQueryEngine:
    """
    CadQuery引擎封装
    
    提供参数化CAD建模功能
    """
    
    def __init__(self):
        self._check_cadquery()
    
    def _check_cadquery(self):
        """检查CadQuery是否可用"""
        try:
            import cadquery
            self._cq = cadquery
            self._available = True
        except ImportError:
            self._available = False
            warnings.warn("CadQuery not available, parametric modeling disabled")
    
    @property
    def available(self) -> bool:
        return self._available
    
    def create_box(self, 
                   length: float, 
                   width: float, 
                   height: float,
                   centered: bool = True) -> Dict:
        """
        创建盒子
        
        Args:
            length: 长度
            width: 宽度
            height: 高度
            centered: 是否居中
            
        Returns:
            网格数据
        """
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        if centered:
            result = self._cq.Workplane("XY").box(length, width, height)
        else:
            result = self._cq.Workplane("XY").box(length, width, height, centered=False)
        
        return self._cq_to_mesh(result)
    
    def create_cylinder(self,
                       radius: float,
                       height: float,
                       centered: bool = True) -> Dict:
        """创建圆柱"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = self._cq.Workplane("XY").cylinder(radius, height)
        return self._cq_to_mesh(result)
    
    def create_sphere(self, radius: float) -> Dict:
        """创建球体"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = self._cq.Workplane("XY").sphere(radius)
        return self._cq_to_mesh(result)
    
    def create_tube(self,
                   inner_radius: float,
                   outer_radius: float,
                   height: float) -> Dict:
        """创建管道"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = (self._cq.Workplane("XY")
                  .circle(outer_radius)
                  .circle(inner_radius)
                  .extrude(height))
        
        return self._cq_to_mesh(result)
    
    def _cq_to_mesh(self, cq_obj) -> Dict:
        """将CadQuery对象转换为网格"""
        # 导出为STL并读取
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
            temp_path = f.name
        
        try:
            cq_obj.val().exportStl(temp_path)
            
            # 读取STL
            try:
                import trimesh
                mesh = trimesh.load(temp_path)
                return {
                    'vertices': mesh.vertices,
                    'faces': mesh.faces
                }
            except ImportError:
                # 如果没有trimesh，返回基本信息
                return {
                    'vertices': np.array([]),
                    'faces': np.array([]),
                    'stl_path': temp_path
                }
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def boolean_union_cq(self, *shapes) -> Dict:
        """CadQuery布尔并集"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = shapes[0]
        for shape in shapes[1:]:
            result = result.union(shape)
        
        return self._cq_to_mesh(result)
    
    def boolean_intersection_cq(self, *shapes) -> Dict:
        """CadQuery布尔交集"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = shapes[0]
        for shape in shapes[1:]:
            result = result.intersect(shape)
        
        return self._cq_to_mesh(result)
    
    def boolean_difference_cq(self, shape1, shape2) -> Dict:
        """CadQuery布尔差集"""
        if not self._available:
            raise RuntimeError("CadQuery not available")
        
        result = shape1.cut(shape2)
        return self._cq_to_mesh(result)
