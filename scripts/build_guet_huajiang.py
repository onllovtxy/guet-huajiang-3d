import bpy
import bmesh
import math
import random
import os
from mathutils import Vector, Euler, Matrix

# ==============================================================================
# 桂林电子科技大学 花江校区 (GUET Huajiang Campus) 3D 场景生成脚本
# Blender 3.4.1+ | 完整场景构建 + 多视角 Cycles 渲染
# ==============================================================================

random.seed(200609)  # 花江校区2006年动工纪念种子

OUT_DIR = os.path.abspath(os.environ.get("OUT_DIR", "./dist"))
os.makedirs(OUT_DIR, exist_ok=True)

BLEND_OUT = os.path.join(OUT_DIR, "GUET_Huajiang_Campus.blend")
GLB_OUT = os.path.join(OUT_DIR, "guet_huajiang.glb")
SKIP_RENDER = os.environ.get("SKIP_RENDER", "0") == "1"
EXPORT_GLB = os.environ.get("EXPORT_GLB", "0") == "1"

# 清空默认场景
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ==============================================================================
# 1. 集合管理 (Collections)
# ==============================================================================
def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


COL_TERRAIN = make_collection("01_Terrain_Karst_地形与喀斯特峰林")
COL_WATER = make_collection("02_Water_相思湖思贤湖与花江")
COL_AXIS = make_collection("03_Central_Axis_南大门与中轴线")
COL_LIBRARY = make_collection("04_Library_花江校区图书馆")
COL_TEACHING = make_collection("05_Teaching_Buildings_教学楼群")
COL_SPORTS_DORMS = make_collection("06_Sports_Dorms_运动场与宿舍区")
COL_GREENERY = make_collection("07_Trees_Greenery_校园植被")
COL_CAM_LIGHT = make_collection("08_Cameras_Lights_相机与灯光")


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 2. 材质系统 (Procedural PBR Materials)
# ==============================================================================
MATS = {}


def get_principled_mat(name, color, roughness=0.6, metallic=0.0, specular=0.5,
                       emission=None, emission_strength=0.0, noise_scale=0.0,
                       noise_bump=0.0):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = specular
    if emission is not None and emission_strength > 0:
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    if noise_scale > 0 and noise_bump > 0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise_bump
        bump.inputs["Distance"].default_value = 0.2
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MATS[name] = mat
    return mat


def create_special_materials():
    get_principled_mat("Grass_Campus", (0.06, 0.17, 0.04), roughness=0.88, noise_scale=0.15, noise_bump=0.18)
    get_principled_mat("Grass_Field", (0.05, 0.23, 0.04), roughness=0.85)
    get_principled_mat("Road_Asphalt", (0.075, 0.08, 0.088), roughness=0.78, noise_scale=0.8, noise_bump=0.06)
    get_principled_mat("Plaza_Granite", (0.36, 0.34, 0.31), roughness=0.60, noise_scale=1.5, noise_bump=0.05)
    get_principled_mat("Plaza_DarkGranite", (0.055, 0.06, 0.065), roughness=0.25, specular=0.75)
    get_principled_mat("Wall_White", (0.66, 0.65, 0.61), roughness=0.72, noise_scale=1.2, noise_bump=0.03)
    get_principled_mat("Wall_WarmCream", (0.60, 0.53, 0.43), roughness=0.74)
    get_principled_mat("Wall_Terracotta", (0.36, 0.13, 0.09), roughness=0.72, noise_scale=2.0, noise_bump=0.06)
    get_principled_mat("Library_Concrete", (0.34, 0.34, 0.32), roughness=0.68, noise_scale=0.9, noise_bump=0.08)
    get_principled_mat("Library_StoneLight", (0.48, 0.46, 0.43), roughness=0.64)
    get_principled_mat("Roof_DarkSlate", (0.08, 0.095, 0.12), roughness=0.58, noise_scale=1.6, noise_bump=0.06)
    get_principled_mat("Roof_MetalGym", (0.42, 0.46, 0.50), roughness=0.32, metallic=0.65)
    get_principled_mat("Glass_Window", (0.04, 0.09, 0.15), roughness=0.06, metallic=0.18, specular=0.95)
    get_principled_mat("Glass_WarmGlow", (0.10, 0.14, 0.18), roughness=0.08, specular=0.9,
                       emission=(1.0, 0.78, 0.42), emission_strength=0.65)
    get_principled_mat("Gold_Calligraphy", (0.92, 0.65, 0.12), roughness=0.20, metallic=0.92,
                       emission=(0.95, 0.68, 0.15), emission_strength=0.15)
    get_principled_mat("Limestone_Monolith", (0.30, 0.28, 0.24), roughness=0.86, noise_scale=1.4, noise_bump=0.38)
    get_principled_mat("Pavilion_Red", (0.40, 0.06, 0.05), roughness=0.45)
    get_principled_mat("Boardwalk_Wood", (0.28, 0.16, 0.09), roughness=0.74, noise_scale=3.0, noise_bump=0.08)
    get_principled_mat("Rail_White", (0.72, 0.72, 0.70), roughness=0.42)
    get_principled_mat("Track_Red", (0.40, 0.08, 0.06), roughness=0.82, noise_scale=2.5, noise_bump=0.05)
    get_principled_mat("Line_White", (0.80, 0.80, 0.78), roughness=0.75)
    get_principled_mat("Court_Blue", (0.07, 0.19, 0.38), roughness=0.72)
    get_principled_mat("Court_Green", (0.07, 0.25, 0.12), roughness=0.72)
    get_principled_mat("Trunk_Brown", (0.15, 0.09, 0.05), roughness=0.9)
    get_principled_mat("Leaf_DeepGreen", (0.035, 0.13, 0.03), roughness=0.76)
    get_principled_mat("Leaf_MidGreen", (0.07, 0.19, 0.04), roughness=0.72)
    get_principled_mat("Leaf_GoldenGreen", (0.22, 0.26, 0.05), roughness=0.70)
    get_principled_mat("Leaf_Osmanthus", (0.32, 0.25, 0.05), roughness=0.70)
    get_principled_mat("Awning_Blue", (0.16, 0.36, 0.62), roughness=0.65)
    get_principled_mat("Awning_Red", (0.65, 0.18, 0.15), roughness=0.65)
    get_principled_mat("Lamp_Glow", (1.0, 0.88, 0.65), roughness=0.2,
                       emission=(1.0, 0.86, 0.58), emission_strength=3.5)

    mat_water = bpy.data.materials.new("Water_Xiangsi")
    mat_water.use_nodes = True
    nt = mat_water.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.085, 0.095, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.028
    bsdf.inputs["Metallic"].default_value = 0.08
    if "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = 0.95
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.333
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.45
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.45
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MATS["Water_Xiangsi"] = mat_water

    mat_karst = bpy.data.materials.new("Karst_Guilin")
    mat_karst.use_nodes = True
    nt = mat_karst.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.88
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.18, 0.19, 0.17, 1.0)
    ramp.color_ramp.elements[1].position = 0.64
    ramp.color_ramp.elements[1].color = (0.03, 0.115, 0.038, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.08
    noise.inputs["Detail"].default_value = 6.0
    mix_col = nt.nodes.new("ShaderNodeMixRGB")
    mix_col.blend_type = 'MULTIPLY'
    mix_col.inputs["Fac"].default_value = 0.35
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 1.0
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    nt.links.new(ramp.outputs["Color"], mix_col.inputs["Color1"])
    nt.links.new(noise.outputs["Color"], mix_col.inputs["Color2"])
    nt.links.new(mix_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MATS["Karst_Guilin"] = mat_karst


create_special_materials()


def add_box(name, loc, size, mat_name, col, rot_z=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col)


def add_cylinder(name, loc, radius, depth, mat_name, col, segments=24, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col)


def load_chinese_font():
    import glob
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Bold.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ] + sorted(glob.glob("/usr/share/fonts/**/*Noto*CJK*Bold*", recursive=True)) \
      + sorted(glob.glob("/usr/share/fonts/**/*Noto*CJK*", recursive=True))
    for path in candidates:
        if os.path.exists(path):
            try:
                fnt = bpy.data.fonts.load(path)
                print(f"Loaded Chinese font: {path}")
                return fnt
            except Exception as e:
                print(f"Font load failed {path}: {e}")
    return None


CJK_FONT = load_chinese_font()


def add_3d_text(name, body, loc, size, mat_name, col, rot=(math.pi / 2, 0, 0),
                extrude=0.12, align_x='CENTER', vertical_stack=False):
    font_curve = bpy.data.curves.new(type="FONT", name=name)
    font_curve.body = "\n".join(list(body)) if vertical_stack else body
    font_curve.size = size
    font_curve.extrude = extrude
    font_curve.bevel_depth = 0.015
    font_curve.align_x = align_x
    font_curve.align_y = 'CENTER'
    if vertical_stack:
        font_curve.space_line = 0.92
    if CJK_FONT:
        font_curve.font = CJK_FONT
    obj = bpy.data.objects.new(name, font_curve)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col)


def lake_depth_at(x, y):
    river_cx = 198.0 + 18.0 * math.sin((y + 60.0) * 0.008) + (28.0 if y < -80 else 0.0) * max(0.0, (-80 - y) / 180.0)
    dist_river = abs(x - river_cx)
    if dist_river < 24.0:
        t = 1.0 - dist_river / 24.0
        return -2.4 * (t ** 0.7)
    if abs(x) < 14.0 and -215.0 < y < -32.0:
        return 0.0
    d_sw = math.hypot((x + 56.0) / 48.0, (y + 52.0) / 46.0)
    d_se = math.hypot((x - 52.0) / 36.0, (y + 52.0) / 38.0)
    d_nw = math.hypot((x + 62.0) / 42.0, (y - 36.0) / 42.0)
    d_ne = math.hypot((x - 55.0) / 32.0, (y - 30.0) / 36.0)
    d_island = math.hypot(x / 40.0, (y - 16.0) / 52.0)
    if d_island < 1.0:
        return 0.0
    d_min = min(d_sw, d_se, d_nw, d_ne)
    if d_min < 1.0:
        t = 1.0 - d_min
        return -2.2 * min(1.0, t * 2.4)
    return 0.0


def hill_height_at(x, y):
    h = 0.0
    d_shengren = math.hypot((x + 8.0) / 32.0, (y - 38.0) / 26.0)
    if d_shengren < 1.0:
        h = max(h, 15.5 * (math.cos(d_shengren * math.pi * 0.5) ** 1.6))
    d_east_hill = math.hypot((x - 148.0) / 26.0, (y + 28.0) / 28.0)
    if d_east_hill < 1.0:
        h = max(h, 24.0 * (math.cos(d_east_hill * math.pi * 0.5) ** 1.4))
    d_nw_hill = math.hypot((x + 195.0) / 72.0, (y - 180.0) / 68.0)
    if d_nw_hill < 1.0:
        h = max(h, 30.0 * (math.cos(d_nw_hill * math.pi * 0.5) ** 1.5))
    return h


def build_terrain_and_water():
    mesh = bpy.data.meshes.new("Campus_Terrain")
    bm = bmesh.new()
    nx, ny = 140, 140
    size = 640.0
    verts_grid = []
    for iy in range(ny + 1):
        row = []
        y = -size / 2 + size * iy / ny
        for ix in range(nx + 1):
            x = -size / 2 + size * ix / nx
            z = lake_depth_at(x, y)
            if z >= 0.0:
                z = hill_height_at(x, y)
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((
                verts_grid[iy][ix], verts_grid[iy][ix + 1],
                verts_grid[iy + 1][ix + 1], verts_grid[iy + 1][ix]
            ))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    terrain = bpy.data.objects.new("Campus_Terrain_校园地形", mesh)
    terrain.data.materials.append(MATS["Grass_Campus"])
    link_obj(terrain, COL_TERRAIN)

    add_box("Outer_Ground", (0, 0, -1.6), (2600, 2600, 1.0), "Grass_Campus", COL_TERRAIN)

    mesh_w = bpy.data.meshes.new("Water_Plane")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=40, size=320.0)
    bm.to_mesh(mesh_w)
    bm.free()
    water = bpy.data.objects.new("Water_Xiangsi_Huajiang_相思湖与花江水面", mesh_w)
    water.location = (0, 0, -0.42)
    water.data.materials.append(MATS["Water_Xiangsi"])
    link_obj(water, COL_WATER)

    karst_specs = [
        (-280, 340, 85, 70, 118, 1), (-160, 380, 95, 75, 138, 2), (-40, 395, 80, 68, 125, 3),
        (85, 375, 90, 75, 145, 4), (210, 360, 88, 72, 132, 5), (330, 300, 95, 80, 148, 6),
        (380, 180, 85, 75, 128, 7), (375, 50, 82, 70, 115, 8), (365, -80, 88, 75, 122, 9),
        (345, -210, 90, 72, 108, 10), (-340, 220, 85, 75, 112, 11), (-370, 90, 80, 70, 102, 12),
        (-360, -60, 82, 68, 95, 13), (-220, 520, 120, 95, 175, 14), (-60, 550, 130, 100, 190, 15),
        (120, 535, 125, 95, 185, 16), (290, 490, 130, 100, 195, 17), (480, 350, 125, 95, 178, 18),
        (510, 140, 120, 95, 168, 19), (490, -70, 115, 90, 155, 20), (-460, 340, 115, 95, 162, 21),
    ]
    for idx, (kx, ky, rx, ry, kh, kseed) in enumerate(karst_specs):
        rng = random.Random(kseed * 137)
        mesh_k = bpy.data.meshes.new(f"Karst_{idx}")
        bm = bmesh.new()
        rings, segs = 18, 28
        ring_verts = []
        for r in range(rings):
            t = r / (rings - 1)
            rad_factor = (1.0 - t ** 1.45) ** 0.80
            z = -2.0 + kh * (t ** 0.88)
            row = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                wobble = (1.0 + 0.22 * math.sin(ang * 4 + kseed)
                          + 0.14 * math.cos(ang * 7 - kseed * 2)
                          + 0.06 * math.sin(ang * 11 + kseed * 3))
                wobble += rng.uniform(-0.04, 0.04) * (1.0 - t * 0.35)
                row.append(bm.verts.new((rx * rad_factor * wobble * math.cos(ang),
                                         ry * rad_factor * wobble * math.sin(ang), z)))
            ring_verts.append(row)
        peak_v = bm.verts.new((rng.uniform(-4, 4), rng.uniform(-4, 4), kh + 2.0))
        for r in range(rings - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((ring_verts[r][s], ring_verts[r][sn], ring_verts[r + 1][sn], ring_verts[r + 1][s]))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_verts[-1][s], ring_verts[-1][sn], peak_v))
        bm.to_mesh(mesh_k)
        bm.free()
        for p in mesh_k.polygons:
            p.use_smooth = True
        kobj = bpy.data.objects.new(f"Karst_Peak_{idx+1:02d}_喀斯特峰", mesh_k)
        kobj.location = (kx, ky, 0.0)
        kobj.data.materials.append(MATS["Karst_Guilin"])
        link_obj(kobj, COL_TERRAIN)


def build_roads_and_south_gate():
    add_box("Road_Lingchao_灵朝路", (0, -232, 0.06), (520, 16, 0.14), "Road_Asphalt", COL_AXIS)
    add_box("Axis_Boulevard_中轴大道", (0, -125, 0.10), (22, 185, 0.20), "Plaza_Granite", COL_AXIS)
    add_box("Axis_CenterStrip", (0, -148, 0.22), (4.5, 95, 0.16), "Grass_Campus", COL_AXIS)
    for sx in (-12.5, 12.5):
        add_box(f"Axis_Canal_{sx}", (sx, -148, 0.12), (2.4, 92, 0.18), "Water_Xiangsi", COL_WATER)
        add_box(f"Axis_Curb_{sx}", (sx + (1.4 if sx > 0 else -1.4), -148, 0.24),
                (0.45, 92, 0.30), "Library_StoneLight", COL_AXIS)

    for ring_idx, (rx, ry, width) in enumerate([(106, 108, 7.5), (168, 162, 8.0)]):
        segs = 96
        mesh_r = bpy.data.meshes.new(f"RingRoad_Continuous_{ring_idx}")
        bm = bmesh.new()
        hw = width * 0.5
        inner_v, outer_v = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            cx, cy = rx * ca, ry * sa - 5.0
            nx, ny = ca / rx, sa / ry
            nl = math.hypot(nx, ny)
            nx, ny = nx / nl, ny / nl
            z_road = 0.14 if lake_depth_at(cx, cy) >= -0.1 else 0.65
            inner_v.append(bm.verts.new((cx - nx * hw, cy - ny * hw, z_road)))
            outer_v.append(bm.verts.new((cx + nx * hw, cy + ny * hw, z_road)))
        for i in range(segs):
            ni = (i + 1) % segs
            a = 2.0 * math.pi * i / segs
            cy = ry * math.sin(a) - 5.0
            cx = rx * math.cos(a)
            if ring_idx == 1 and cy < -166 and abs(cx) < 58:
                continue
            bm.faces.new((inner_v[i], outer_v[i], outer_v[ni], inner_v[ni]))
        bm.to_mesh(mesh_r)
        bm.free()
        ro_obj = bpy.data.objects.new(f"RingRoad_{ring_idx}_环校主路", mesh_r)
        ro_obj.data.materials.append(MATS["Road_Asphalt"])
        link_obj(ro_obj, COL_AXIS)

    add_cylinder("Plaza_Shishengqing_师生情广场", (0, -96, 0.14), 22.0, 0.24, "Plaza_Granite", COL_AXIS, segments=48)
    add_box("Motto_Stone_Base", (0, -96, 0.45), (9.5, 2.8, 0.6), "Plaza_DarkGranite", COL_AXIS)
    mesh_ms = bpy.data.meshes.new("Motto_Stone")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(7.8, 1.5, 2.8), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)
    rng_ms = random.Random(42)
    for v in bm.verts:
        v.co.x += rng_ms.uniform(-0.22, 0.22)
        v.co.y += rng_ms.uniform(-0.12, 0.12)
        v.co.z += rng_ms.uniform(-0.18, 0.18)
    bm.to_mesh(mesh_ms)
    bm.free()
    for p in mesh_ms.polygons:
        p.use_smooth = True
    ms_obj = bpy.data.objects.new("Motto_Stone_校训石", mesh_ms)
    ms_obj.location = (0, -96, 2.0)
    ms_obj.data.materials.append(MATS["Limestone_Monolith"])
    link_obj(ms_obj, COL_AXIS)
    add_3d_text("Text_Motto_校训", "正德厚学  笃行致新", (0, -96.88, 2.1),
                0.78, "Gold_Calligraphy", COL_AXIS, rot=(math.pi / 2, 0, 0), extrude=0.06)

    add_cylinder("SouthGate_Plaza_南门广场", (0, -212, 0.12), 28.0, 0.20, "Plaza_Granite", COL_AXIS, segments=48)
    add_cylinder("Gate_Flowerbed", (0, -212, 0.42), 5.6, 0.65, "Library_StoneLight", COL_AXIS, segments=32)
    add_cylinder("Gate_Flowerbed_Soil", (0, -212, 0.72), 5.1, 0.20, "Grass_Campus", COL_AXIS, segments=32)

    mesh_mono = bpy.data.meshes.new("Gate_Monolith")
    bm = bmesh.new()
    rings, segs = 12, 14
    rng_g = random.Random(1960)
    rv = []
    for r in range(rings):
        t = r / (rings - 1)
        z = t * 10.2
        rx = 1.55 * (1.0 - 0.38 * (t ** 1.4))
        ry = 0.95 * (1.0 - 0.32 * (t ** 1.3))
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            flat_y = -0.68 if math.sin(a) < -0.5 else math.sin(a)
            w = 1.0 + rng_g.uniform(-0.10, 0.10)
            row.append(bm.verts.new((rx * w * math.cos(a), ry * w * flat_y, z)))
        rv.append(row)
    top_v = bm.verts.new((0.15, 0.0, 10.65))
    for r in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rv[r][s], rv[r][sn], rv[r + 1][sn], rv[r + 1][s]))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rv[-1][s], rv[-1][sn], top_v))
    bm.to_mesh(mesh_mono)
    bm.free()
    for p in mesh_mono.polygons:
        p.use_smooth = True
    mono = bpy.data.objects.new("SouthGate_Monolith_桂电校名巨石", mesh_mono)
    mono.location = (0, -212.0, 0.5)
    mono.data.materials.append(MATS["Limestone_Monolith"])
    link_obj(mono, COL_AXIS)

    for bx, by, sx, sy, sz in [(-2.8, -211.8, 2.1, 1.4, 2.1), (2.8, -211.6, 2.0, 1.5, 2.4), (-2.3, -213.1, 1.35, 1.0, 0.95)]:
        mesh_b = bpy.data.meshes.new("Gate_Boulder")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co.x *= sx * rng_g.uniform(0.85, 1.15)
            v.co.y *= sy * rng_g.uniform(0.85, 1.15)
            v.co.z *= sz * rng_g.uniform(0.85, 1.15)
        bm.to_mesh(mesh_b)
        bm.free()
        for p in mesh_b.polygons:
            p.use_smooth = True
        bo = bpy.data.objects.new("Gate_SideBoulder", mesh_b)
        bo.location = (bx, by, 1.1)
        bo.data.materials.append(MATS["Limestone_Monolith"])
        link_obj(bo, COL_AXIS)

    add_3d_text("Text_GUET_Gate_校名", "桂林电子科技大学", (0, -212.82, 6.05),
                0.98, "Gold_Calligraphy", COL_AXIS, rot=(math.pi / 2, 0, 0),
                extrude=0.10, vertical_stack=True)

    for side in (-1, 1):
        gx = side * 19.5
        add_box(f"Gate_House_{side}", (gx, -212, 2.1), (7.0, 5.5, 4.2), "Library_StoneLight", COL_AXIS)
        add_box(f"Gate_House_Roof_{side}", (gx, -212, 4.35), (8.6, 6.8, 0.45), "Roof_DarkSlate", COL_AXIS)
        add_box(f"Gate_House_Glass_{side}", (gx, -214.8, 2.1), (4.8, 0.2, 2.4), "Glass_WarmGlow", COL_AXIS)
        add_box(f"Gate_WingWall_{side}", (side * 33.0, -216, 1.4), (20.0, 1.2, 2.8), "Library_Concrete", COL_AXIS)


def build_library():
    lx, ly = 0.0, -12.0
    add_box("Lib_Podium_台基", (lx, ly, 0.8), (74.0, 48.0, 1.6), "Plaza_Granite", COL_LIBRARY)
    add_box("Lib_MainBody_主楼", (lx, ly + 2.0, 11.2), (66.0, 38.0, 19.6), "Library_Concrete", COL_LIBRARY)
    add_box("Lib_RoofCanopy_顶层挑檐", (lx, ly + 0.5, 21.8), (71.0, 44.0, 2.2), "Library_StoneLight", COL_LIBRARY)
    add_box("Lib_RoofParapet_女儿墙", (lx, ly + 0.5, 23.2), (68.0, 41.0, 0.9), "Roof_DarkSlate", COL_LIBRARY)
    add_box("Lib_AtriumGlass_玻璃中庭", (lx, ly - 15.2, 5.8), (38.0, 4.0, 9.6), "Glass_WarmGlow", COL_LIBRARY)
    for mx in range(-18, 19, 3):
        add_box(f"Lib_Mullion_{mx}", (lx + mx, ly - 17.25, 5.8), (0.18, 0.25, 9.6), "Roof_DarkSlate", COL_LIBRARY)
    for mz in (3.6, 6.2, 8.8):
        add_box(f"Lib_Transom_{mz}", (lx, ly - 17.28, mz), (38.2, 0.25, 0.22), "Roof_DarkSlate", COL_LIBRARY)
    add_box("Lib_MidBeam_主入口挑檐", (lx, ly - 17.5, 11.2), (68.5, 5.5, 1.8), "Library_StoneLight", COL_LIBRARY)
    add_box("Lib_UpperGlass_上层幕墙", (lx, ly - 17.2, 16.2), (64.5, 1.0, 8.4), "Glass_Window", COL_LIBRARY)
    for fx in range(-32, 33, 2):
        fin_h = 8.8 if abs(fx) > 14 else 4.6
        fin_z = 16.3 if abs(fx) > 14 else 14.2
        add_box(f"Lib_Fin_{fx}", (lx + fx, ly - 18.0, fin_z), (0.42, 1.35, fin_h), "Library_StoneLight", COL_LIBRARY)
    for side in (-1, 1):
        sx = lx + side * 33.2
        add_box(f"Lib_SideGlass_{side}", (sx, ly + 2.0, 12.0), (0.6, 32.0, 15.0), "Glass_Window", COL_LIBRARY)
        for fy in range(-12, 17, 4):
            add_box(f"Lib_SideFin_{side}_{fy}", (sx + side * 0.4, ly + fy, 12.0),
                    (1.0, 0.5, 16.5), "Library_StoneLight", COL_LIBRARY)
    add_3d_text("Text_Library_CN_图书馆", "圖  書  館", (lx, ly - 19.05, 15.4),
                2.55, "Gold_Calligraphy", COL_LIBRARY, rot=(math.pi / 2, 0, 0), extrude=0.18)
    add_3d_text("Text_Library_EN", "L I B R A R Y", (lx, ly - 18.95, 12.7),
                0.85, "Gold_Calligraphy", COL_LIBRARY, rot=(math.pi / 2, 0, 0), extrude=0.10)
    for s in range(6):
        add_box(f"Lib_Step_{s}", (lx, ly - 21.0 - s * 0.85, 1.45 - s * 0.24),
                (34.0 + s * 1.2, 0.95, 0.26), "Plaza_Granite", COL_LIBRARY)
    add_box("Lib_FrontPlaza_图书馆前广场", (lx, ly - 35.0, 0.14), (72.0, 26.0, 0.24), "Plaza_Granite", COL_LIBRARY)
    fx, fy = lx, ly - 35.5
    add_box("Lib_FountainPool_水池", (fx, fy, 0.35), (17.5, 11.5, 0.45), "Plaza_DarkGranite", COL_LIBRARY)
    add_box("Lib_FountainWater", (fx, fy, 0.52), (16.2, 10.2, 0.15), "Water_Xiangsi", COL_WATER)
    for tier in range(5):
        tw = 13.0 - tier * 2.1
        td = 7.8 - tier * 1.25
        add_box(f"Lib_FountainTier_{tier}", (fx, fy, 0.65 + tier * 0.32),
                (tw, td, 0.32), "Plaza_DarkGranite", COL_LIBRARY)
    for bx in (-14.5, -10.5, 10.5, 14.5):
        add_box(f"Lib_Bench_{bx}", (bx, fy - 0.5, 0.55), (2.4, 0.65, 0.45), "Boardwalk_Wood", COL_LIBRARY)


def build_pavilion(name, x, y, z, scale=1.0):
    add_cylinder(f"{name}_Base", (x, y, z + 0.4 * scale), 4.6 * scale, 0.8 * scale,
                 "Plaza_Granite", COL_AXIS, segments=6)
    for i in range(6):
        ang = math.pi / 3 * i
        px = x + 3.4 * scale * math.cos(ang)
        py = y + 3.4 * scale * math.sin(ang)
        add_cylinder(f"{name}_Pillar_{i}", (px, py, z + 2.6 * scale), 0.22 * scale, 3.8 * scale,
                     "Pavilion_Red", COL_AXIS, segments=12)
    for layer, (rad, h_off, cone_h) in enumerate([(5.6, 4.7, 2.2), (3.8, 6.4, 2.1)]):
        mesh = bpy.data.meshes.new(f"{name}_Roof_{layer}")
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=rad * scale, radius2=0.25 * scale, depth=cone_h * scale
        )
        bm.to_mesh(mesh)
        bm.free()
        ro = bpy.data.objects.new(f"{name}_Roof_{layer}", mesh)
        ro.location = (x, y, z + h_off * scale)
        ro.data.materials.append(MATS["Roof_DarkSlate"])
        link_obj(ro, COL_AXIS)
    add_cylinder(f"{name}_Finial", (x, y, z + 7.6 * scale), 0.32 * scale, 0.65 * scale,
                 "Gold_Calligraphy", COL_AXIS, segments=12)


def build_waterfront_and_bridges():
    z_hong = hill_height_at(-8.0, 38.0)
    build_pavilion("Hong_Pavilion_鸿亭", -8.0, 38.0, z_hong - 0.5, scale=1.15)
    build_pavilion("Yuan_Pavilion_远亭", -72.0, 62.0, 0.1, scale=0.95)
    boardwalk_segments = [
        (14, -46, 56, -46, 3.6), (56, -46, 76, -30, 3.6),
        (-14, -46, -52, -50, 3.6), (-52, -50, -86, -34, 3.6),
        (28, 12, 68, 22, 3.4),
    ]
    for idx, (x0, y0, x1, y1, w) in enumerate(boardwalk_segments):
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        length = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        add_box(f"Boardwalk_Deck_{idx}", (cx, cy, 0.55), (length, w, 0.25), "Boardwalk_Wood", COL_WATER, rot_z=ang)
        nx, ny = -math.sin(ang), math.cos(ang)
        for s in (-1, 1):
            rx = cx + nx * (w * 0.46) * s
            ry = cy + ny * (w * 0.46) * s
            add_box(f"Boardwalk_RailTop_{idx}_{s}", (rx, ry, 1.35), (length, 0.14, 0.14), "Rail_White", COL_WATER, rot_z=ang)
            add_box(f"Boardwalk_RailMid_{idx}_{s}", (rx, ry, 0.95), (length, 0.10, 0.10), "Rail_White", COL_WATER, rot_z=ang)
            n_posts = max(3, int(length / 5.0))
            for p in range(n_posts + 1):
                t = p / n_posts
                px = x0 + (x1 - x0) * t + nx * (w * 0.46) * s
                py = y0 + (y1 - y0) * t + ny * (w * 0.46) * s
                add_box(f"Post_{idx}_{s}_{p}", (px, py, 0.95), (0.16, 0.16, 0.95), "Rail_White", COL_WATER, rot_z=ang)
                if p % 2 == 0:
                    add_cylinder(f"Pier_{idx}_{s}_{p}", (px, py, -0.55), 0.24, 2.2, "Library_Concrete", COL_WATER, segments=8)
    add_box("Huajiang_Bridge_Deck_花江大桥", (198, 88, 2.2), (62, 11.5, 0.8), "Road_Asphalt", COL_AXIS)
    for sy in (-5.4, 5.4):
        add_box(f"Huajiang_Bridge_Rail_{sy}", (198, 88 + sy, 3.1), (62, 0.4, 1.0), "Rail_White", COL_AXIS)
    for px in (178, 190, 206, 218):
        add_cylinder(f"Huajiang_Bridge_Pier_{px}", (px, 88, -0.2), 1.4, 4.6, "Library_Concrete", COL_AXIS, segments=12)


def build_teaching_building(name, x, y, w, d, floors=5, rot_z=0.0, wall_mat="Wall_White",
                            roof_style="gable", col=COL_TEACHING):
    h = floors * 3.55
    add_box(f"{name}_Body", (x, y, h * 0.5), (w, d, h), wall_mat, col, rot_z=rot_z)
    for fl in range(floors):
        fz = fl * 3.55 + 1.95
        add_box(f"{name}_Win_{fl}", (x, y, fz), (w + 0.16, d + 0.16, 1.65),
                "Glass_WarmGlow" if fl == 0 else "Glass_Window", col, rot_z=rot_z)
        add_box(f"{name}_Ledge_{fl}", (x, y, fz + 0.95), (w + 0.45, d + 0.45, 0.22),
                wall_mat, col, rot_z=rot_z)
    if roof_style == "gable":
        mesh = bpy.data.meshes.new(f"{name}_GableRoof")
        bm = bmesh.new()
        hw, hd = w * 0.5 + 0.7, d * 0.5 + 0.7
        rh = min(4.2, d * 0.24)
        v1 = bm.verts.new((-hw, -hd, 0))
        v2 = bm.verts.new((hw, -hd, 0))
        v3 = bm.verts.new((hw, hd, 0))
        v4 = bm.verts.new((-hw, hd, 0))
        v5 = bm.verts.new((-hw, 0, rh))
        v6 = bm.verts.new((hw, 0, rh))
        bm.faces.new((v1, v2, v6, v5))
        bm.faces.new((v3, v4, v5, v6))
        bm.faces.new((v4, v1, v5))
        bm.faces.new((v2, v3, v6))
        bm.faces.new((v1, v4, v3, v2))
        bm.to_mesh(mesh)
        bm.free()
        ro = bpy.data.objects.new(f"{name}_Roof", mesh)
        ro.location = (x, y, h)
        ro.rotation_euler = (0, 0, rot_z)
        ro.data.materials.append(MATS["Roof_DarkSlate"])
        link_obj(ro, col)
    else:
        add_box(f"{name}_FlatRoof", (x, y, h + 0.55), (w + 0.8, d + 0.8, 1.1), "Roof_DarkSlate", col, rot_z=rot_z)


def build_courtyard_cluster(prefix, cx, cy, rot_z=0.0, wall_mat="Wall_White"):
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    def local_to_world(lx, ly):
        return cx + lx * ca - ly * sa, cy + lx * sa + ly * ca
    wx, wy = local_to_world(0, 12)
    build_teaching_building(f"{prefix}_Main", wx, wy, 36, 11, floors=5, rot_z=rot_z, wall_mat=wall_mat)
    lx1, ly1 = local_to_world(-13.5, -2.5)
    build_teaching_building(f"{prefix}_WestWing", lx1, ly1, 20, 10, floors=4, rot_z=rot_z + math.pi / 2, wall_mat=wall_mat)
    rx1, ry1 = local_to_world(13.5, -2.5)
    build_teaching_building(f"{prefix}_EastWing", rx1, ry1, 20, 10, floors=4, rot_z=rot_z + math.pi / 2, wall_mat=wall_mat)


def build_all_teaching_buildings():
    build_courtyard_cluster("Teaching_01_一教", 96, -26, rot_z=math.radians(82), wall_mat="Wall_White")
    build_courtyard_cluster("Teaching_02_二教", 98, 28, rot_z=math.radians(98), wall_mat="Wall_White")
    build_courtyard_cluster("Teaching_03_三教", 82, 78, rot_z=math.radians(125), wall_mat="Wall_White")
    build_teaching_building("Yifu_SciTech_逸夫科技楼", 68, -88, 42, 16, floors=6,
                            rot_z=math.radians(32), wall_mat="Wall_Terracotta", roof_style="flat")
    build_teaching_building("Teaching_04_四教", 118, -84, 34, 13, floors=5,
                            rot_z=math.radians(52), wall_mat="Wall_White")
    build_teaching_building("Admin_Building_行政办公楼", 52, -142, 46, 15, floors=6,
                            rot_z=math.radians(15), wall_mat="Wall_WarmCream", roof_style="flat")
    build_teaching_building("Lab_Building_十一教实验楼", -52, -138, 40, 14, floors=5,
                            rot_z=math.radians(-18), wall_mat="Wall_White")
    build_courtyard_cluster("Teaching_16_十六教", 136, 62, rot_z=math.radians(102), wall_mat="Wall_White")
    for idx, (hx, hy, hw, hd, fl) in enumerate([
        (248, 128, 36, 14, 6), (262, 92, 32, 14, 7),
        (252, 56, 38, 14, 6), (295, 110, 34, 14, 5)
    ]):
        build_teaching_building(f"Huigu_花江慧谷_{idx+1}", hx, hy, hw, hd, floors=fl,
                                rot_z=math.radians(-12), wall_mat="Wall_White", roof_style="flat")


def build_athletic_track(name, cx, cy, rot_z=0.0, scale=1.0):
    straight, outer_r, inner_r = 50.0 * scale, 28.0 * scale, 21.0 * scale
    def make_stadium_mesh(mname, s_len, rad, height):
        mesh = bpy.data.meshes.new(mname)
        bm = bmesh.new()
        pts, segs = [], 20
        for i in range(segs + 1):
            a = -math.pi / 2 + math.pi * i / segs
            pts.append((s_len * 0.5 + rad * math.cos(a), rad * math.sin(a)))
        for i in range(segs + 1):
            a = math.pi / 2 + math.pi * i / segs
            pts.append((-s_len * 0.5 + rad * math.cos(a), rad * math.sin(a)))
        bot = [bm.verts.new((px, py, 0)) for px, py in pts]
        top = [bm.verts.new((px, py, height)) for px, py in pts]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        n = len(pts)
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((bot[i], bot[ni], top[ni], top[i]))
        bm.to_mesh(mesh)
        bm.free()
        return mesh
    track_o = bpy.data.objects.new(f"{name}_红跑道", make_stadium_mesh(f"{name}_Track", straight, outer_r, 0.16))
    track_o.location = (cx, cy, 0.04)
    track_o.rotation_euler = (0, 0, rot_z)
    track_o.data.materials.append(MATS["Track_Red"])
    link_obj(track_o, COL_SPORTS_DORMS)
    field_o = bpy.data.objects.new(f"{name}_足球场", make_stadium_mesh(f"{name}_Field", straight, inner_r, 0.22))
    field_o.location = (cx, cy, 0.05)
    field_o.rotation_euler = (0, 0, rot_z)
    field_o.data.materials.append(MATS["Grass_Field"])
    link_obj(field_o, COL_SPORTS_DORMS)
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    add_box(f"{name}_MidLine", (cx, cy, 0.29), (0.4 * scale, inner_r * 1.85, 0.04),
            "Line_White", COL_SPORTS_DORMS, rot_z=rot_z)
    gx, gy = cx - sa * (outer_r + 6.5 * scale), cy + ca * (outer_r + 6.5 * scale)
    for tier in range(4):
        tx = cx - sa * (outer_r + (4.0 + tier * 1.6) * scale)
        ty = cy + ca * (outer_r + (4.0 + tier * 1.6) * scale)
        add_box(f"{name}_Stand_{tier}", (tx, ty, (0.6 + tier * 0.65) * scale),
                (straight * 0.95, 1.5 * scale, (1.2 + tier * 1.3) * scale),
                "Library_StoneLight", COL_SPORTS_DORMS, rot_z=rot_z)
    add_box(f"{name}_StandRoof", (gx, gy, 5.8 * scale), (straight * 0.98, 9.5 * scale, 0.45 * scale),
            "Roof_MetalGym", COL_SPORTS_DORMS, rot_z=rot_z)


def build_sports_and_dorms():
    build_athletic_track("Main_Stadium_西区主运动场", -138, 12, rot_z=math.pi / 2, scale=0.88)
    build_athletic_track("North_Stadium_北区运动场", -48, 178, rot_z=math.pi / 2, scale=0.68)
    for row in range(2):
        for col_i in range(3):
            add_box(f"Bball_Court_{row}_{col_i}", (-152 + col_i * 15.5, -56 - row * 22.0, 0.14), (13.0, 19.5, 0.18),
                    "Court_Blue" if (row + col_i) % 2 == 0 else "Court_Green", COL_SPORTS_DORMS)
    gx, gy = -142, -108
    add_box("Gym_Base_体育馆主体", (gx, gy, 5.5), (46, 34, 11.0), "Library_StoneLight", COL_SPORTS_DORMS, rot_z=math.radians(-18))
    add_box("Gym_Glass", (gx, gy, 5.0), (46.4, 34.4, 5.2), "Glass_Window", COL_SPORTS_DORMS, rot_z=math.radians(-18))
    add_cylinder("Gym_DomeRoof", (gx, gy, 11.2), 19.0, 48.0, "Roof_MetalGym", COL_SPORTS_DORMS,
                 segments=24, rot=(0, math.pi / 2, math.radians(-18)))
    bpy.data.objects["Gym_DomeRoof"].scale = (0.36, 1.0, 1.0)
    dorm_arcs = [
        (-25, 0, 212, 165, 222, 6, "Yiyuan_怡园宿舍"),
        (-15, 0, 208, 128, 158, 4, "Qinyuan_沁园宿舍"),
        (-10, 25, 205, 76, 114, 5, "Xinyuan_馨园宿舍"),
        (-15, -35, 196, 228, 256, 4, "Yayuan_雅园宿舍"),
    ]
    for cx, cy, rad, a_start, a_end, count, zname in dorm_arcs:
        for i in range(count):
            t = i / max(1, count - 1)
            ang = math.radians(a_start + (a_end - a_start) * t)
            build_teaching_building(
                f"{zname}_{i+1:02d}", cx + rad * math.cos(ang), cy + rad * math.sin(ang), 34.0, 11.5, floors=6,
                rot_z=ang + math.pi / 2, wall_mat="Wall_WarmCream" if i % 2 == 0 else "Wall_White",
                roof_style="gable", col=COL_SPORTS_DORMS
            )
    for i in range(6):
        sx, sy = -112 + i * 11.5, -118 - i * 3.5
        add_box(f"Shop_{i}", (sx, sy, 3.8), (9.5, 9.0, 7.6), "Wall_WarmCream", COL_SPORTS_DORMS, rot_z=math.radians(-16))
        add_box(f"Shop_Win_{i}", (sx, sy, 2.0), (9.7, 9.2, 2.4), "Glass_WarmGlow", COL_SPORTS_DORMS, rot_z=math.radians(-16))
        add_box(f"Shop_Awning_{i}", (sx, sy - 4.8, 3.6), (9.2, 1.8, 0.25),
                "Awning_Red" if i % 2 == 0 else "Awning_Blue", COL_SPORTS_DORMS, rot_z=math.radians(-16))


def create_tree_prototypes():
    prototypes = []
    for idx, lmat in enumerate(["Leaf_DeepGreen", "Leaf_MidGreen", "Leaf_GoldenGreen"]):
        mesh = bpy.data.meshes.new(f"Tree_Proto_{idx}")
        bm = bmesh.new()
        ret_t = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.35, radius2=0.18, depth=3.2)
        for v in ret_t["verts"]:
            v.co.z += 1.6
        for f in bm.faces:
            f.material_index = 0
        rng_t = random.Random(100 + idx * 31)
        for cx, cy, cz, rad in [(0.0, 0.0, 4.8, 2.55), (1.1, 0.6, 4.1, 1.85), (-1.0, -0.7, 4.3, 1.95), (0.2, -0.9, 5.6, 1.65)]:
            ret_c = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
            for v in ret_c["verts"]:
                v.co.x = v.co.x * rng_t.uniform(0.85, 1.15) + cx
                v.co.y = v.co.y * rng_t.uniform(0.85, 1.15) + cy
                v.co.z = v.co.z * rng_t.uniform(0.72, 1.02) + cz
            for f in bm.faces:
                if f.verts[0] in ret_c["verts"]:
                    f.material_index = 1
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        mesh.materials.append(MATS["Trunk_Brown"])
        mesh.materials.append(MATS[lmat])
        prototypes.append(mesh)
    return prototypes


def populate_campus_trees():
    protos = create_tree_prototypes()
    tree_positions = []
    for y in range(-198, -50, 12):
        tree_positions.append((-15.8, y, 0.0, 1.15))
        tree_positions.append((15.8, y, 0.0, 1.15))
    for tx, ty, sc in [
        (-25, -42, 1.55), (-32, -32, 1.4), (25, -42, 1.55), (32, -30, 1.45),
        (-20, -52, 1.3), (20, -52, 1.3), (-38, -20, 1.35), (38, -20, 1.35)
    ]:
        tree_positions.append((tx, ty, 0.0, sc))
    for tx in range(-56, 57, 9):
        if abs(tx) < 25:
            continue
        tree_positions.append((tx, -220 + random.uniform(-3, 3), 0.0, random.uniform(1.1, 1.5)))
        tree_positions.append((tx, -202 + random.uniform(-3, 3), 0.0, random.uniform(1.0, 1.4)))
    for _ in range(75):
        ang = random.uniform(0, 2 * math.pi)
        r = random.uniform(7.5, 29.0)
        tx, ty = -8.0 + r * math.cos(ang), 38.0 + r * 0.82 * math.sin(ang)
        tz = hill_height_at(tx, ty)
        if tz > 1.2:
            tree_positions.append((tx, ty, tz - 0.3, random.uniform(0.95, 1.45)))
    for _ in range(380):
        tx, ty = random.uniform(-220, 230), random.uniform(-205, 215)
        if lake_depth_at(tx, ty) < -0.05:
            continue
        if abs(tx) < 42 and -62 < ty < 22:
            continue
        if abs(tx) < 22 and -225 < ty < -45:
            continue
        if -170 < tx < -105 and -130 < ty < 60:
            continue
        if -75 < tx < -20 and 145 < ty < 210:
            continue
        if 72 < tx < 155 and -105 < ty < 95 and random.random() < 0.72:
            continue
        tree_positions.append((tx, ty, hill_height_at(tx, ty), random.uniform(0.9, 1.55)))
    for idx, (tx, ty, tz, sc) in enumerate(tree_positions):
        obj = bpy.data.objects.new(f"Tree_{idx:04d}", protos[idx % len(protos)])
        obj.location = (tx, ty, tz)
        obj.rotation_euler = (0, 0, random.uniform(0, 2 * math.pi))
        obj.scale = (sc, sc, sc * random.uniform(0.88, 1.15))
        link_obj(obj, COL_GREENERY)
    for y in range(-192, -55, 22):
        for sx in (-10.8, 10.8):
            add_cylinder(f"LampPole_{sx}_{y}", (sx, y, 2.8), 0.10, 5.6, "Roof_DarkSlate", COL_AXIS, segments=8)
            add_cylinder(f"LampHead_{sx}_{y}", (sx, y, 5.75), 0.28, 0.35, "Lamp_Glow", COL_AXIS, segments=10)


def setup_world_and_lighting():
    world = bpy.data.worlds.new("Guilin_GoldenHour_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.11
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_disc = True
    sky.sun_size = math.radians(1.4)
    sky.sun_intensity = 0.85
    sky.sun_elevation = math.radians(19.0)
    sky.sun_rotation = math.radians(232.0)
    sky.air_density = 1.45
    sky.dust_density = 1.65
    sky.ozone_density = 1.4
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_aimed_camera(name, loc, target, lens=35.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = loc
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_obj(cam_obj, COL_CAM_LIGHT)
    return cam_obj


def setup_cameras():
    cams = [
        add_aimed_camera("Cam_01_Aerial_Overview_全景鸟瞰", (-185, -310, 175), (12, 18, 12), lens=28.0),
        add_aimed_camera("Cam_02_Library_Plaza_图书馆广场", (-12, -88, 10.5), (0, -16, 10.2), lens=26.0),
        add_aimed_camera("Cam_03_Xiangsi_Lake_相思湖畔", (22, -88, 5.2), (88, -14, 11.5), lens=28.0),
        add_aimed_camera("Cam_04_South_Gate_南大门校名石", (8.5, -231, 4.6), (0, -206, 5.7), lens=34.0),
    ]
    scene.camera = cams[0]
    return cams


def configure_render():
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    try:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'
    scene.view_settings.exposure = -0.25


def main():
    build_terrain_and_water()
    build_roads_and_south_gate()
    build_library()
    build_waterfront_and_bridges()
    build_all_teaching_buildings()
    build_sports_and_dorms()
    populate_campus_trees()
    setup_world_and_lighting()
    cams = setup_cameras()
    configure_render()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"Saved Blender project: {BLEND_OUT}")

    if EXPORT_GLB:
        for obj in list(bpy.data.objects):
            if obj.type == 'FONT':
                bpy.ops.object.select_all(action='DESELECT')
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.convert(target='MESH')
        bpy.ops.export_scene.gltf(
            filepath=GLB_OUT,
            export_format='GLB',
            export_cameras=True,
            export_lights=False,
            export_materials='EXPORT',
        )
        print(f"Exported WebGL model: {GLB_OUT}")

    if not SKIP_RENDER:
        render_names = [
            "01_GUET_Huajiang_Aerial.png",
            "02_GUET_Huajiang_Library.png",
            "03_GUET_Huajiang_XiangsiLake.png",
            "04_GUET_Huajiang_SouthGate.png",
        ]
        for cam, fname in zip(cams, render_names):
            scene.camera = cam
            scene.render.filepath = os.path.join(OUT_DIR, fname)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
