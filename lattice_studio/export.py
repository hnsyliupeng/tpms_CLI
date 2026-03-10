"""
模型导出器

支持多种格式导出:
- STL: 3D打印标准格式
- OBJ: 通用3D格式
- STEP: CAD标准格式 (需要CadQuery)
- PLY: 点云格式
- VTK: 科学计算可视化
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
import json
import struct
import warnings


class ModelExporter:
    """
    模型导出器
    
    将网格数据导出为各种格式
    """
    
    @staticmethod
    def export_stl(mesh: Dict, 
                   filepath: str,
                   binary: bool = True,
                   header: str = "Bioinspired Lattice Studio") -> bool:
        """
        导出STL文件
        
        Args:
            mesh: 网格数据 {'vertices': ..., 'faces': ...}
            filepath: 输出路径
            binary: 是否为二进制格式
            header: 文件头
            
        Returns:
            是否成功
        """
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        if binary:
            return ModelExporter._write_stl_binary(filepath, vertices, faces, header)
        else:
            return ModelExporter._write_stl_ascii(filepath, vertices, faces, header)
    
    @staticmethod
    def _write_stl_binary(filepath: str, 
                          vertices: np.ndarray, 
                          faces: np.ndarray,
                          header: str) -> bool:
        """写入二进制STL"""
        try:
            with open(filepath, 'wb') as f:
                # 写入头部 (80字节)
                header_bytes = header.encode('ascii')[:80].ljust(80, b'\x00')
                f.write(header_bytes)
                
                # 写入面数 (4字节)
                f.write(struct.pack('<I', len(faces)))
                
                # 写入每个面
                for face in faces:
                    # 计算法向量
                    v0 = vertices[face[0]]
                    v1 = vertices[face[1]]
                    v2 = vertices[face[2]]
                    
                    edge1 = v1 - v0
                    edge2 = v2 - v0
                    normal = np.cross(edge1, edge2)
                    norm = np.linalg.norm(normal)
                    if norm > 0:
                        normal = normal / norm
                    
                    # 法向量
                    f.write(struct.pack('<fff', *normal))
                    
                    # 三个顶点
                    for v in [v0, v1, v2]:
                        f.write(struct.pack('<fff', *v))
                    
                    # 属性字节
                    f.write(struct.pack('<H', 0))
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write STL: {e}")
            return False
    
    @staticmethod
    def _write_stl_ascii(filepath: str,
                         vertices: np.ndarray,
                         faces: np.ndarray,
                         header: str) -> bool:
        """写入ASCII STL"""
        try:
            with open(filepath, 'w') as f:
                f.write(f"solid {header}\n")
                
                for face in faces:
                    v0 = vertices[face[0]]
                    v1 = vertices[face[1]]
                    v2 = vertices[face[2]]
                    
                    # 计算法向量
                    edge1 = v1 - v0
                    edge2 = v2 - v0
                    normal = np.cross(edge1, edge2)
                    norm = np.linalg.norm(normal)
                    if norm > 0:
                        normal = normal / norm
                    
                    f.write(f"  facet normal {normal[0]} {normal[1]} {normal[2]}\n")
                    f.write("    outer loop\n")
                    f.write(f"      vertex {v0[0]} {v0[1]} {v0[2]}\n")
                    f.write(f"      vertex {v1[0]} {v1[1]} {v1[2]}\n")
                    f.write(f"      vertex {v2[0]} {v2[1]} {v2[2]}\n")
                    f.write("    endloop\n")
                    f.write("  endfacet\n")
                
                f.write(f"endsolid {header}\n")
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write STL: {e}")
            return False
    
    @staticmethod
    def export_obj(mesh: Dict,
                   filepath: str,
                   material_file: Optional[str] = None) -> bool:
        """
        导出OBJ文件
        
        Args:
            mesh: 网格数据
            filepath: 输出路径
            material_file: 材质文件路径
            
        Returns:
            是否成功
        """
        vertices = mesh['vertices']
        faces = mesh['faces']
        normals = mesh.get('normals')
        
        try:
            with open(filepath, 'w') as f:
                f.write("# Bioinspired Lattice Studio OBJ Export\n")
                f.write(f"# Vertices: {len(vertices)}, Faces: {len(faces)}\n\n")
                
                if material_file:
                    f.write(f"mtllib {material_file}\n\n")
                
                # 写入顶点
                for v in vertices:
                    f.write(f"v {v[0]} {v[1]} {v[2]}\n")
                
                f.write("\n")
                
                # 写入法向量
                if normals is not None:
                    for n in normals:
                        f.write(f"vn {n[0]} {n[1]} {n[2]}\n")
                    f.write("\n")
                
                # 写入面 (OBJ索引从1开始)
                if normals is not None:
                    for i, face in enumerate(faces):
                        f.write(f"f {face[0]+1}//{i+1} {face[1]+1}//{i+1} {face[2]+1}//{i+1}\n")
                else:
                    for face in faces:
                        f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write OBJ: {e}")
            return False
    
    @staticmethod
    def export_ply(mesh: Dict,
                   filepath: str,
                   binary: bool = True) -> bool:
        """
        导出PLY文件
        
        Args:
            mesh: 网格数据
            filepath: 输出路径
            binary: 是否为二进制格式
            
        Returns:
            是否成功
        """
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        if binary:
            return ModelExporter._write_ply_binary(filepath, vertices, faces)
        else:
            return ModelExporter._write_ply_ascii(filepath, vertices, faces)
    
    @staticmethod
    def _write_ply_ascii(filepath: str, vertices: np.ndarray, faces: np.ndarray) -> bool:
        """写入ASCII PLY"""
        try:
            with open(filepath, 'w') as f:
                f.write("ply\n")
                f.write("format ascii 1.0\n")
                f.write(f"element vertex {len(vertices)}\n")
                f.write("property float x\n")
                f.write("property float y\n")
                f.write("property float z\n")
                f.write(f"element face {len(faces)}\n")
                f.write("property list uchar int vertex_indices\n")
                f.write("end_header\n")
                
                for v in vertices:
                    f.write(f"{v[0]} {v[1]} {v[2]}\n")
                
                for face in faces:
                    f.write(f"3 {face[0]} {face[1]} {face[2]}\n")
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write PLY: {e}")
            return False
    
    @staticmethod
    def _write_ply_binary(filepath: str, vertices: np.ndarray, faces: np.ndarray) -> bool:
        """写入二进制PLY"""
        try:
            with open(filepath, 'wb') as f:
                # 头部
                header = (
                    "ply\n"
                    "format binary_little_endian 1.0\n"
                    f"element vertex {len(vertices)}\n"
                    "property float x\n"
                    "property float y\n"
                    "property float z\n"
                    f"element face {len(faces)}\n"
                    "property list uchar int vertex_indices\n"
                    "end_header\n"
                )
                f.write(header.encode('ascii'))
                
                # 顶点
                for v in vertices:
                    f.write(struct.pack('<fff', v[0], v[1], v[2]))
                
                # 面
                for face in faces:
                    f.write(struct.pack('<B', 3))  # 三角形
                    f.write(struct.pack('<iii', face[0], face[1], face[2]))
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write PLY: {e}")
            return False
    
    @staticmethod
    def export_vtk(mesh: Dict,
                   filepath: str,
                   additional_data: Optional[Dict[str, np.ndarray]] = None) -> bool:
        """
        导出VTK文件
        
        Args:
            mesh: 网格数据
            filepath: 输出路径
            additional_data: 附加数据字段
            
        Returns:
            是否成功
        """
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        try:
            with open(filepath, 'w') as f:
                f.write("# vtk DataFile Version 3.0\n")
                f.write("Bioinspired Lattice Studio Export\n")
                f.write("ASCII\n")
                f.write("DATASET POLYDATA\n\n")
                
                # 顶点
                f.write(f"POINTS {len(vertices)} float\n")
                for v in vertices:
                    f.write(f"{v[0]} {v[1]} {v[2]}\n")
                
                f.write("\n")
                
                # 面
                total_ints = len(faces) * 4  # 每面: 3 + 顶点数
                f.write(f"POLYGONS {len(faces)} {total_ints}\n")
                for face in faces:
                    f.write(f"3 {face[0]} {face[1]} {face[2]}\n")
                
                # 附加数据
                if additional_data:
                    for name, data in additional_data.items():
                        if len(data.shape) == 1:
                            # 标量数据
                            f.write(f"\nPOINT_DATA {len(vertices)}\n")
                            f.write(f"SCALARS {name} float 1\n")
                            f.write("LOOKUP_TABLE default\n")
                            for val in data:
                                f.write(f"{val}\n")
            
            return True
        except Exception as e:
            warnings.warn(f"Failed to write VTK: {e}")
            return False
    
    @staticmethod
    def export_json(mesh: Dict,
                    filepath: str,
                    metadata: Optional[Dict] = None) -> bool:
        """
        导出JSON格式
        
        Args:
            mesh: 网格数据
            filepath: 输出路径
            metadata: 元数据
            
        Returns:
            是否成功
        """
        data = {
            'vertices': mesh['vertices'].tolist(),
            'faces': mesh['faces'].tolist(),
        }
        
        if 'normals' in mesh:
            data['normals'] = mesh['normals'].tolist()
        
        if metadata:
            data['metadata'] = metadata
        
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            warnings.warn(f"Failed to write JSON: {e}")
            return False


def export_step_with_cadquery(mesh: Dict, filepath: str) -> bool:
    """
    使用CadQuery导出STEP文件
    
    Args:
        mesh: 网格数据
        filepath: 输出路径
        
    Returns:
        是否成功
    """
    try:
        import cadquery as cq
        
        # 从网格创建CadQuery对象
        # 注意：这是一个简化的实现
        # 实际需要更复杂的几何重建
        
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        # 创建面
        wires = []
        for face in faces:
            v0, v1, v2 = [tuple(vertices[i]) for i in face]
            # 创建边和线
            wire = cq.Wire.makePolygon([v0, v1, v2, v0])
            wires.append(wire)
        
        # 创建面
        cq_faces = [cq.Face.makeFromWires(w) for w in wires]
        
        # 创建壳体
        shell = cq.Shell.makeShell(cq_faces)
        
        # 创建实体
        solid = cq.Solid.makeSolid(shell)
        
        # 导出
        solid.exportStep(filepath)
        
        return True
    except ImportError:
        warnings.warn("CadQuery not available for STEP export")
        return False
    except Exception as e:
        warnings.warn(f"Failed to export STEP: {e}")
        return False


def generate_metadata_json(filepath: str,
                          model_info: Dict,
                          structure_type: str,
                          gradient_type: str,
                          bio_inspiration: str) -> bool:
    """
    生成元数据JSON文件
    
    Args:
        filepath: 输出路径
        model_info: 模型信息
        structure_type: 结构类型
        gradient_type: 梯度类型
        bio_inspiration: 生物启发源
        
    Returns:
        是否成功
    """
    import datetime
    
    metadata = {
        'version': '1.0.0',
        'generator': 'Bioinspired Lattice Studio',
        'timestamp': datetime.datetime.now().isoformat(),
        'model': {
            'file': model_info.get('filename', 'unknown'),
            'vertices': model_info.get('num_vertices', 0),
            'faces': model_info.get('num_faces', 0),
            'bounding_box': model_info.get('bounding_box', {}),
        },
        'structure': {
            'type': structure_type,
            'gradient_type': gradient_type,
            'bio_inspiration': bio_inspiration,
        },
        'quality': {
            'watertight': model_info.get('watertight', None),
            'manifold': model_info.get('manifold', None),
            'self_intersecting': model_info.get('self_intersecting', None),
        }
    }
    
    try:
        with open(filepath, 'w') as f:
            json.dump(metadata, f, indent=2)
        return True
    except Exception as e:
        warnings.warn(f"Failed to write metadata: {e}")
        return False
