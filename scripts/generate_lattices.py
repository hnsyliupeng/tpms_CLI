"""
Blender Python脚本 - 生成生物启发式晶格结构

此脚本可以在Blender中直接运行，生成各种TPMS和生物结构

使用方法:
1. 打开Blender
2. 切换到Scripting工作区
3. 打开此脚本
4. 点击运行

或者在命令行运行:
blender --background --python generate_lattices.py
"""

import bpy
import bmesh
import math
import numpy as np
from mathutils import Vector
import os


def clear_scene():
    """清除场景中的所有对象"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    
    # 清除孤立数据
    for block in bpy.data.meshes:
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        if block.users == 0:
            bpy.data.materials.remove(block)


def create_material(name, color, metallic=0.0, roughness=0.5):
    """创建材质"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # 清除默认节点
    nodes.clear()
    
    # 创建节点
    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (400, 0)
    
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)
    
    # 设置颜色
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    
    # 连接
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    
    return mat


# ==================== TPMS函数 ====================

def gyroid(x, y, z):
    """Gyroid TPMS"""
    return math.sin(x) * math.cos(y) + math.sin(y) * math.cos(z) + math.sin(z) * math.cos(x)


def schwarz_p(x, y, z):
    """Schwarz P TPMS"""
    return math.cos(x) + math.cos(y) + math.cos(z)


def schwarz_d(x, y, z):
    """Schwarz D TPMS"""
    return (math.sin(x) * math.sin(y) * math.sin(z) +
            math.sin(x) * math.cos(y) * math.cos(z) +
            math.cos(x) * math.sin(y) * math.cos(z) +
            math.cos(x) * math.cos(y) * math.sin(z))


def neovius(x, y, z):
    """Neovius TPMS"""
    return 3 * (math.cos(x) + math.cos(y) + math.cos(z)) + 4 * math.cos(x) * math.cos(y) * math.cos(z)


def schoen_iwp(x, y, z):
    """Schoen IWP TPMS"""
    return (2 * (math.cos(x) * math.cos(y) + math.cos(y) * math.cos(z) + math.cos(z) * math.cos(x)) -
            (math.cos(2*x) + math.cos(2*y) + math.cos(2*z)))


# ==================== 网格生成 ====================

def create_tpms_mesh(surface_func, cell_size=1.0, repeat_cell=2, resolution=40, offset=0.5, name="TPMS"):
    """
    使用Marching Cubes算法创建TPMS网格
    """
    import mathutils
    
    # 创建网格
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    # 创建BMesh
    bm = bmesh.new()
    
    # 生成体素场
    n = resolution * repeat_cell
    field = np.zeros((n, n, n))
    
    k = 2 * math.pi / cell_size
    
    for i in range(n):
        for j in range(n):
            for k_idx in range(n):
                x = k * (i / n - 0.5) * repeat_cell
                y = k * (j / n - 0.5) * repeat_cell
                z = k * (k_idx / n - 0.5) * repeat_cell
                field[i, j, k_idx] = surface_func(x, y, z)
    
    # 使用marching cubes提取等值面
    try:
        from skimage import measure
        
        verts, faces, normals, values = measure.marching_cubes(
            field, level=0.0,
            spacing=(cell_size * repeat_cell / n,) * 3
        )
        
        # 添加顶点和面
        vertex_map = {}
        for v in verts:
            vert = bm.verts.new(v - cell_size * repeat_cell / 2)
            vertex_map[tuple(v)] = vert
        
        bm.verts.ensure_lookup_table()
        
        for f in faces:
            try:
                bm.faces.new([
                    bm.verts[f[0]],
                    bm.verts[f[1]],
                    bm.verts[f[2]]
                ])
            except:
                pass
        
        # 更新网格
        bm.to_mesh(mesh)
        bm.free()
        
        # 重新计算法线
        mesh.update()
        mesh.calc_normals()
        
        return obj
        
    except ImportError:
        print("scikit-image not available, using simpler method")
        return None


def create_tpms_voxel(surface_func, cell_size=1.0, repeat_cell=2, resolution=20, offset=0.5, name="TPMS"):
    """
    使用体素方法创建TPMS网格（简化版，不需要scikit-image）
    """
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    bm = bmesh.new()
    
    n = resolution * repeat_cell
    k = 2 * math.pi / cell_size
    
    voxel_size = cell_size * repeat_cell / n
    
    for i in range(n):
        for j in range(n):
            for k_idx in range(n):
                x = k * (i / n - 0.5) * repeat_cell
                y = k * (j / n - 0.5) * repeat_cell
                z = k * (k_idx / n - 0.5) * repeat_cell
                
                value = surface_func(x, y, z)
                
                if abs(value) < offset:
                    # 创建小立方体
                    px = (i / n - 0.5) * cell_size * repeat_cell
                    py = (j / n - 0.5) * cell_size * repeat_cell
                    pz = (k_idx / n - 0.5) * cell_size * repeat_cell
                    
                    # 添加顶点
                    v0 = bm.verts.new((px, py, pz))
                    v1 = bm.verts.new((px + voxel_size, py, pz))
                    v2 = bm.verts.new((px + voxel_size, py + voxel_size, pz))
                    v3 = bm.verts.new((px, py + voxel_size, pz))
                    v4 = bm.verts.new((px, py, pz + voxel_size))
                    v5 = bm.verts.new((px + voxel_size, py, pz + voxel_size))
                    v6 = bm.verts.new((px + voxel_size, py + voxel_size, pz + voxel_size))
                    v7 = bm.verts.new((px, py + voxel_size, pz + voxel_size))
    
    bm.to_mesh(mesh)
    bm.free()
    
    return obj


# ==================== 生物结构 ====================

def create_bone_structure(scale=1.0, name="Bone"):
    """创建骨骼结构 - 外层皮质骨 + 内部松质骨"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    bm = bmesh.new()
    
    # 外层皮质骨（圆柱壳）
    outer_radius = scale * 0.5
    inner_radius = scale * 0.35
    height = scale * 2
    segments = 24
    
    # 外圆柱
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=segments,
        radius1=outer_radius,
        radius2=outer_radius,
        depth=height,
        location=(0, 0, 0)
    )
    
    # 创建内腔（通过布尔减法）
    inner_mesh = bpy.data.meshes.new("inner")
    inner_obj = bpy.data.objects.new("inner", inner_mesh)
    inner_bm = bmesh.new()
    
    bmesh.ops.create_cone(
        inner_bm,
        cap_ends=True,
        segments=segments,
        radius1=inner_radius,
        radius2=inner_radius,
        depth=height * 0.9,
        location=(0, 0, 0)
    )
    
    inner_bm.to_mesh(inner_mesh)
    inner_bm.free()
    
    # 合并到主网格
    bm.to_mesh(mesh)
    bm.free()
    
    # 应用修改器
    solidify = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    solidify.thickness = 0.05 * scale
    
    return obj


def create_nacre_structure(scale=1.0, layers=10, name="Nacre"):
    """创建珍珠层结构 - 砖-灰浆层叠"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    bm = bmesh.new()
    
    brick_length = scale / 5
    brick_width = scale / 5
    brick_height = scale / layers
    
    n_bricks_x = 5
    n_bricks_y = 5
    
    for layer in range(layers):
        offset_x = 0.5 * brick_length if layer % 2 == 1 else 0
        
        for i in range(n_bricks_x):
            for j in range(n_bricks_y):
                x = i * brick_length + offset_x - scale / 2
                y = j * brick_width - scale / 2
                z = layer * brick_height - scale / 2
                
                # 创建砖块
                bmesh.ops.create_cube(
                    bm,
                    size=1.0,
                    calc_uvs=True,
                    matrix=mathutils.Matrix.Translation((x + brick_length/2, y + brick_width/2, z + brick_height/2)) @
                           mathutils.Matrix.Scale(brick_length * 0.95, 4, (1, 0, 0)) @
                           mathutils.Matrix.Scale(brick_width * 0.95, 4, (0, 1, 0)) @
                           mathutils.Matrix.Scale(brick_height * 0.9, 4, (0, 0, 1))
                )
    
    bm.to_mesh(mesh)
    bm.free()
    
    return obj


def create_dna_helix(scale=1.0, turns=3, name="DNA"):
    """创建DNA双螺旋结构"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    
    bm = bmesh.new()
    
    helix_radius = scale * 0.3
    tube_radius = scale * 0.05
    height = scale * 2
    points_per_turn = 20
    
    # 创建两条螺旋管
    for chain in range(2):
        chain_offset = math.pi if chain == 1 else 0
        
        for i in range(points_per_turn * turns):
            t = i / (points_per_turn * turns)
            theta = 2 * math.pi * turns * t + chain_offset
            z = t * height - height / 2
            
            x = helix_radius * math.cos(theta)
            y = helix_radius * math.sin(theta)
            
            # 在每个点创建小球
            bmesh.ops.create_uvsphere(
                bm,
                u_segments=8,
                v_segments=4,
                radius=tube_radius,
                matrix=mathutils.Matrix.Translation((x, y, z))
            )
    
    bm.to_mesh(mesh)
    bm.free()
    
    # 添加平滑着色
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    
    return obj


# ==================== 导出函数 ====================

def export_to_stl(obj, filepath):
    """导出为STL"""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.stl(
        filepath=filepath,
        use_selection=True,
        global_scale=1.0,
        use_mesh_modifiers=True
    )
    obj.select_set(False)


def export_to_obj(obj, filepath):
    """导出为OBJ"""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.obj(
        filepath=filepath,
        use_selection=True,
        global_scale=1.0
    )
    obj.select_set(False)


def save_blend_file(filepath):
    """保存Blender文件"""
    bpy.ops.wm.save_as_mainfile(filepath=filepath)


# ==================== 主程序 ====================

def main():
    """主程序 - 生成所有模型"""
    
    print("=" * 60)
    print("  Bioinspired Lattice Studio - Blender Generator")
    print("=" * 60)
    
    # 清除场景
    clear_scene()
    
    # 设置输出目录
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(output_dir, "output")
    os.makedirs(output_dir, exist_ok=True)
    
    # 定义要生成的TPMS类型
    tpms_types = [
        ("Gyroid", gyroid, 0.5),
        ("SchwarzP", schwarz_p, 0.4),
        ("SchwarzD", schwarz_d, 0.5),
        ("Neovius", neovius, 0.4),
        ("SchoenIWP", schoen_iwp, 0.5),
    ]
    
    objects = []
    
    # 生成TPMS模型
    print("\n[1] 生成TPMS模型...")
    for i, (name, func, offset) in enumerate(tpms_types):
        print(f"  - 生成 {name}...")
        
        try:
            obj = create_tpms_mesh(
                func,
                cell_size=1.0,
                repeat_cell=2,
                resolution=30,
                offset=offset,
                name=name
            )
            
            if obj:
                # 应用材质
                mat = create_material(f"{name}_Mat", (0.2, 0.6, 0.8))
                obj.data.materials.append(mat)
                
                # 移动位置
                obj.location.x = (i - 2) * 3
                
                objects.append(obj)
                print(f"    ✓ {name} 创建成功")
            else:
                print(f"    ✗ {name} 创建失败 (需要scikit-image)")
                
        except Exception as e:
            print(f"    ✗ {name} 创建失败: {str(e)}")
    
    # 生成生物结构
    print("\n[2] 生成生物结构...")
    
    # 骨骼结构
    try:
        bone = create_bone_structure(scale=1.0, name="Bone")
        mat = create_material("Bone_Mat", (0.9, 0.85, 0.7), metallic=0.0, roughness=0.8)
        bone.data.materials.append(mat)
        bone.location.x = 6
        objects.append(bone)
        print("  ✓ Bone 创建成功")
    except Exception as e:
        print(f"  ✗ Bone 创建失败: {str(e)}")
    
    # 珍珠层结构
    try:
        nacre = create_nacre_structure(scale=1.5, layers=8, name="Nacre")
        mat = create_material("Nacre_Mat", (0.9, 0.7, 0.5), metallic=0.3, roughness=0.3)
        nacre.data.materials.append(mat)
        nacre.location.x = 9
        objects.append(nacre)
        print("  ✓ Nacre 创建成功")
    except Exception as e:
        print(f"  ✗ Nacre 创建失败: {str(e)}")
    
    # DNA结构
    try:
        dna = create_dna_helix(scale=1.0, turns=3, name="DNA")
        mat = create_material("DNA_Mat", (0.2, 0.5, 0.2), metallic=0.1, roughness=0.5)
        dna.data.materials.append(mat)
        dna.location.x = 12
        objects.append(dna)
        print("  ✓ DNA 创建成功")
    except Exception as e:
        print(f"  ✗ DNA 创建失败: {str(e)}")
    
    # 设置相机和灯光
    print("\n[3] 设置场景...")
    
    # 添加相机
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = (15, -15, 10)
    cam_obj.rotation_euler = (math.radians(60), 0, math.radians(45))
    
    # 添加灯光
    light_data = bpy.data.lights.new("Light", type='SUN')
    light_obj = bpy.data.objects.new("Light", light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = (5, -5, 10)
    light_data.energy = 3
    
    # 设置渲染引擎
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.samples = 64
    
    # 导出
    print("\n[4] 导出模型...")
    
    export_dir = os.path.join(output_dir, "exports")
    os.makedirs(export_dir, exist_ok=True)
    
    for obj in objects:
        try:
            name = obj.name
            export_to_stl(obj, os.path.join(export_dir, f"{name}.stl"))
            export_to_obj(obj, os.path.join(export_dir, f"{name}.obj"))
            print(f"  ✓ {name} 导出完成")
        except Exception as e:
            print(f"  ✗ {name} 导出失败: {str(e)}")
    
    # 保存Blender文件
    blend_path = os.path.join(output_dir, "lattices.blend")
    save_blend_file(blend_path)
    print(f"\n[5] Blender文件已保存: {blend_path}")
    
    # 渲染预览图
    print("\n[6] 渲染预览...")
    render_path = os.path.join(output_dir, "preview.png")
    bpy.context.scene.render.filepath = render_path
    bpy.context.scene.render.resolution_x = 1920
    bpy.context.scene.render.resolution_y = 1080
    bpy.ops.render.render(write_still=True)
    print(f"  预览图已保存: {render_path}")
    
    print("\n" + "=" * 60)
    print("  完成!")
    print("=" * 60)


# 运行
if __name__ == "__main__":
    main()
