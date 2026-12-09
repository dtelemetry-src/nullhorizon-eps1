import bpy
import math
import os
import random
from mathutils import Vector, noise

# =====================================================================
# NULL HORIZON - core/base_setup.py (Custom, Blender 4.2+ / EEVEE Next)
# Semua fungsi standar BAB 3.2 dipertahankan. Aset khusus seri ditambahkan di bagian bawah.
# Konvensi: karakter menghadap +Y, kamera standar berada di -Y (penonton melihat punggung kru).
# =====================================================================

MOOD_PRESETS = {
    "abyssal_void": {
        "bg_bottom": (0.002, 0.004, 0.009, 1.0),
        "bg_top": (0.008, 0.020, 0.036, 1.0),
        "fog_color": (0.05, 0.20, 0.27, 1.0),
        "fog_density": 0.042,
        "key_color": (0.70, 0.88, 1.0),
        "rim_color": (0.15, 0.65, 1.0),
        "fill_color": (0.18, 0.08, 0.32),
        "holo_color": (0.05, 0.85, 1.0, 1.0),
        "warm_color": (1.0, 0.72, 0.25, 1.0),
    },
    "toxic_mist": {
        "bg_bottom": (0.005, 0.010, 0.007, 1.0),
        "bg_top": (0.015, 0.032, 0.022, 1.0),
        "fog_color": (0.10, 0.26, 0.16, 1.0),
        "fog_density": 0.055,
        "key_color": (0.75, 0.95, 0.80),
        "rim_color": (0.10, 0.85, 0.45),
        "fill_color": (0.25, 0.22, 0.08),
        "holo_color": (0.20, 1.0, 0.55, 1.0),
        "warm_color": (0.95, 0.85, 0.30, 1.0),
    },
    "noir_amber": {
        "bg_bottom": (0.006, 0.005, 0.004, 1.0),
        "bg_top": (0.022, 0.016, 0.012, 1.0),
        "fog_color": (0.28, 0.20, 0.12, 1.0),
        "fog_density": 0.035,
        "key_color": (1.0, 0.78, 0.45),
        "rim_color": (0.85, 0.22, 0.12),
        "fill_color": (0.14, 0.16, 0.22),
        "holo_color": (1.0, 0.70, 0.25, 1.0),
        "warm_color": (1.0, 0.78, 0.45, 1.0),
    },
    "crimson_alert": {
        "bg_bottom": (0.012, 0.003, 0.004, 1.0),
        "bg_top": (0.035, 0.006, 0.008, 1.0),
        "fog_color": (0.32, 0.06, 0.08, 1.0),
        "fog_density": 0.050,
        "key_color": (1.0, 0.35, 0.30),
        "rim_color": (1.0, 0.08, 0.10),
        "fill_color": (0.12, 0.14, 0.20),
        "holo_color": (1.0, 0.18, 0.15, 1.0),
        "warm_color": (1.0, 0.45, 0.20, 1.0),
    },
    "cold_clinical": {
        "bg_bottom": (0.008, 0.012, 0.018, 1.0),
        "bg_top": (0.025, 0.038, 0.055, 1.0),
        "fog_color": (0.16, 0.24, 0.34, 1.0),
        "fog_density": 0.030,
        "key_color": (0.88, 0.94, 1.0),
        "rim_color": (0.20, 0.75, 1.0),
        "fill_color": (0.15, 0.20, 0.28),
        "holo_color": (0.30, 0.85, 1.0, 1.0),
        "warm_color": (1.0, 0.85, 0.60, 1.0),
    },
    # Preset tambahan khusus NULL HORIZON: tubuh Entitas di balik kaca (violet-teal organik)
    "entity_dusk": {
        "bg_bottom": (0.004, 0.002, 0.008, 1.0),
        "bg_top": (0.018, 0.008, 0.030, 1.0),
        "fog_color": (0.16, 0.07, 0.24, 1.0),
        "fog_density": 0.046,
        "key_color": (0.85, 0.70, 1.0),
        "rim_color": (0.55, 0.15, 0.90),
        "fill_color": (0.05, 0.20, 0.22),
        "holo_color": (0.65, 0.30, 1.0, 1.0),
        "warm_color": (1.0, 0.55, 0.25, 1.0),
    },
}


def init_scene(duration_sec=8, fps=30, output_mp4="//../renders/scene_01.mp4",
               mood="abyssal_void", bg_color=None, fog_density=None, fog_color=None):
    """Inisialisasi scene 9:16 (1080x1920), EEVEE Next, AgX, Gradient World, Volumetric Fog & Fog Glow."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    preset = MOOD_PRESETS.get(mood, MOOD_PRESETS["abyssal_void"])

    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'

    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = max(1, int(round(duration_sec * fps)))

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    scene.render.filepath = output_mp4

    # World Background Gradient + Volumetric Scatter
    world = bpy.data.worlds.new("StoryWorld")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = 1.0

    tex_coord = nodes.new("ShaderNodeTexCoord")
    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    map_range = nodes.new("ShaderNodeMapRange")
    map_range.inputs["From Min"].default_value = -0.2
    map_range.inputs["From Max"].default_value = 0.8
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.name = "SkyRamp"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = bg_color if bg_color else preset["bg_bottom"]
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = bg_color if bg_color else preset["bg_top"]

    links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])
    links.new(sep_xyz.outputs["Z"], map_range.inputs["Value"])
    links.new(map_range.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    f_dens = preset["fog_density"] if fog_density is None else fog_density
    f_col = preset["fog_color"] if fog_color is None else fog_color
    if f_dens > 0:
        vol = nodes.new("ShaderNodeVolumeScatter")
        vol.name = "FogVolume"
        vol.inputs["Color"].default_value = f_col
        vol.inputs["Density"].default_value = f_dens
        vol.inputs["Anisotropy"].default_value = 0.62
        links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Tone Mapping AgX & Compositor Fog Glow
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.use_nodes = True
    tree = scene.node_tree
    for n in list(tree.nodes):
        tree.nodes.remove(n)
    rl = tree.nodes.new('CompositorNodeRLayers')
    glare = tree.nodes.new('CompositorNodeGlare')
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'MEDIUM'
    glare.threshold = 1.15
    glare.size = 7
    comp = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(rl.outputs['Image'], glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'], comp.inputs['Image'])

    return scene


def apply_detail_stack(obj, bevel_width=0.014, segments=2, smooth=True):
    """Menambahkan Bevel dengan clamp_overlap agar sudut menangkap pantulan cahaya tanpa artefak."""
    if obj.type != 'MESH':
        return obj
    bevel = obj.modifiers.new(name="Bevel", type='BEVEL')
    bevel.width = bevel_width
    bevel.segments = segments
    bevel.use_clamp_overlap = True
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def make_pbr_mat(name, color_rgba, roughness=0.5, metallic=0.15):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def make_weathered_metal(name, base_rgba=(0.06, 0.08, 0.11, 1.0), metallic=0.75,
                         rough_min=0.22, rough_max=0.68, noise_scale=9.0, bump_strength=0.06):
    """Material logam/batu prosedural bertekstur mikro (variasi kilap & bump halus di bawah cahaya gloomy)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = metallic

    tex_coord = nodes.new("ShaderNodeTexCoord")
    noise_node = nodes.new("ShaderNodeTexNoise")
    noise_node.inputs["Scale"].default_value = noise_scale
    noise_node.inputs["Detail"].default_value = 6.0
    noise_node.inputs["Roughness"].default_value = 0.6

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.02

    links.new(tex_coord.outputs["Object"], noise_node.inputs["Vector"])
    links.new(noise_node.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(noise_node.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_glow_mat(name, color_rgba, strength=8.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color_rgba
    em.inputs["Strength"].default_value = strength
    mat.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_hologram_mat(name, color_rgba=(0.05, 0.85, 1.0, 1.0), strength=5.0, scanline_scale=45.0):
    """Material hologram transparan dengan garis scanline horizontal."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color_rgba
    em.inputs["Strength"].default_value = strength

    tex_coord = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs["Scale"].default_value = scanline_scale

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.18, 0.18, 0.18, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)

    links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix.inputs[1])
    links.new(em.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_glass_mat(name, color_rgba=(0.55, 0.80, 0.95, 0.18), roughness=0.06):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = color_rgba[3]
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    return mat


def spawn_stylized_crew(name, location=(0, 0, 0), suit_color=(0.10, 0.18, 0.32, 1.0),
                        skin_color=(0.48, 0.32, 0.24, 1.0), hair_color=(0.04, 0.04, 0.05, 1.0),
                        accent_color=None, eye_glow_color=None, pose="standing",
                        headwear="none", prop="none", rot_z_deg=0, breathing=True, walk_steps=0):
    """
    Generator karakter stylized 2.5D berartikulasi penuh (torso, lengan 2-segmen, kaki, headwear, prop).
    Karakter menghadap +Y. Headwear: none, hood, helmet, bowler_hat, officer_hat, cap (peci/taqiyah).
    Mengembalikan dictionary bagian tubuh untuk dianimasikan per bagian di scene_XX.py.
    """
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(name + "_Root", None)
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rot_z_deg))
    col.objects.link(root)

    skin_mat = make_pbr_mat(name + "_Skin", skin_color, roughness=0.55, metallic=0.0)
    suit_mat = make_weathered_metal(name + "_Suit", suit_color, metallic=0.18, rough_min=0.35, rough_max=0.65)
    dark_trim = make_pbr_mat(name + "_DarkTrim", (0.03, 0.035, 0.045, 1.0), roughness=0.5, metallic=0.3)
    hair_mat = make_pbr_mat(name + "_Hair", hair_color, roughness=0.82, metallic=0.0)
    trim_mat = make_glow_mat(name + "_Accent", accent_color, strength=4.0) if accent_color else suit_mat

    z_hip = 0.42 if pose in ("seated", "kneeling") else 0.78
    # Rotasi X negatif = badan condong ke depan (+Y)
    if pose == "kneeling":
        torso_tilt = math.radians(-25)
    elif pose in ("seated", "typing"):
        torso_tilt = math.radians(-10)
    elif pose == "defensive":
        torso_tilt = math.radians(6)
    else:
        torso_tilt = 0.0

    if pose == "kneeling":
        torso_y, collar_y, head_y, sh_y = 0.10, 0.20, 0.27, 0.12
    elif pose in ("seated", "typing"):
        torso_y, collar_y, head_y, sh_y = 0.02, 0.05, 0.08, 0.04
    else:
        torso_y, collar_y, head_y, sh_y = 0.0, 0.0, 0.0, 0.0

    # 1. Pelvis / Pinggul & Kaki
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.22, location=(0, 0, z_hip))
    pelvis = bpy.context.active_object
    pelvis.scale = (1.12, 0.75, 1.0)
    pelvis.data.materials.append(dark_trim)
    apply_detail_stack(pelvis, 0.015)
    pelvis.parent = root

    legs = {}
    for side_lbl, s in (("L", -1), ("R", 1)):
        if pose == "seated":
            leg_loc, leg_rot, leg_len = (s * 0.12, 0.24, 0.36), (math.radians(-85), 0, 0), 0.48
        elif pose == "kneeling":
            leg_loc, leg_rot, leg_len = (s * 0.13, -0.15, 0.20), (math.radians(78), 0, 0), 0.46
        else:
            leg_loc, leg_rot, leg_len = (s * 0.12, 0.0, 0.38), (0, 0, 0), 0.74
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.085, depth=leg_len, location=leg_loc, rotation=leg_rot)
        leg = bpy.context.active_object
        leg.data.materials.append(dark_trim)
        apply_detail_stack(leg, 0.012)
        leg.parent = root
        legs[side_lbl] = leg

    # 2. Torso & Kerah Leher
    torso_z = z_hip + 0.36
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.24, depth=0.62, location=(0, torso_y, torso_z))
    torso = bpy.context.active_object
    torso.scale = (1.25, 0.76, 1.0)
    torso.rotation_euler = (torso_tilt, 0, 0)
    torso.data.materials.append(suit_mat)
    apply_detail_stack(torso, 0.022)
    torso.parent = root

    collar_z = torso_z + (0.30 if pose == "kneeling" else 0.34)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.11, depth=0.14, location=(0, collar_y, collar_z))
    collar = bpy.context.active_object
    collar.data.materials.append(dark_trim)
    collar.parent = root

    # 3. Lengan 2-Segmen (Upper Arm + Forearm) sesuai Pose
    pose_arms = {
        "standing": ((-10, 8, 0), (-22, 0, 0), (-10, -8, 0), (-22, 0, 0)),
        "seated": ((-35, 10, 0), (-75, 0, 0), (-35, -10, 0), (-75, 0, 0)),
        "typing": ((-38, 12, -10), (-82, 0, 15), (-38, -12, 10), (-82, 0, -15)),
        "kneeling": ((-65, 8, 0), (-45, 0, 0), (-65, -8, 0), (-45, 0, 0)),
        "pointing": ((-12, 10, 0), (-20, 0, 0), (-88, -5, 0), (-95, 0, 0)),
        "defensive": ((-45, 15, -20), (-115, 0, 25), (-45, -15, 20), (-115, 0, -25)),
        "hands_behind_back": ((18, 6, 15), (42, 0, -25), (18, -6, -15), (42, 0, 25)),
    }
    ua_l_r, fa_l_r, ua_r_r, fa_r_r = pose_arms.get(pose, pose_arms["standing"])
    arms = {}
    for side_lbl, s, u_rot, f_rot in (("L", -1, ua_l_r, fa_l_r), ("R", 1, ua_r_r, fa_r_r)):
        sh_loc = (s * 0.32, sh_y, torso_z + 0.22)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16, radius=0.072, depth=0.30,
            location=(sh_loc[0], sh_loc[1] - 0.05 * math.sin(math.radians(u_rot[0])), sh_loc[2] - 0.12),
            rotation=tuple(math.radians(a) for a in u_rot))
        u_arm = bpy.context.active_object
        u_arm.data.materials.append(suit_mat)
        apply_detail_stack(u_arm, 0.012)
        u_arm.parent = root

        fa_y = sh_loc[1] - 0.18 * math.sin(math.radians(u_rot[0])) - 0.12 * math.sin(math.radians(f_rot[0]))
        fa_z = sh_loc[2] - 0.24 * math.cos(math.radians(u_rot[0])) - 0.10 * math.cos(math.radians(f_rot[0]))
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16, radius=0.060, depth=0.28,
            location=(sh_loc[0] * 0.92, fa_y, fa_z),
            rotation=tuple(math.radians(a) for a in f_rot))
        f_arm = bpy.context.active_object
        f_arm.data.materials.append(suit_mat)
        apply_detail_stack(f_arm, 0.010)
        f_arm.parent = root
        arms[side_lbl] = (u_arm, f_arm)

    # 4. Kepala, Rambut, Headwear & Eye Glow Opsional
    head_z = (torso_z + 0.42) if pose == "kneeling" else (torso_z + 0.54)
    head_pivot = bpy.data.objects.new(name + "_HeadPivot", None)
    head_pivot.location = (0, head_y, head_z)
    head_pivot.parent = root
    col.objects.link(head_pivot)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.20, location=(0, 0, 0))
    head = bpy.context.active_object
    head.scale = (0.94, 1.0, 1.08)
    head.data.materials.append(skin_mat)
    head.parent = head_pivot

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.212, location=(0, -0.02, 0.03))
    hair = bpy.context.active_object
    hair.scale = (0.98, 1.02, 1.05)
    hair.data.materials.append(hair_mat)
    hair.parent = head_pivot

    hw_obj = None
    if headwear == "hood":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.245, location=(0, -0.01, 0.03))
        hw_obj = bpy.context.active_object
        hw_obj.scale = (1.02, 1.08, 1.12)
        hw_obj.data.materials.append(suit_mat)
        hw_obj.parent = head_pivot
    elif headwear == "helmet":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.25, location=(0, 0, 0.01))
        hw_obj = bpy.context.active_object
        hw_obj.data.materials.append(suit_mat)
        hw_obj.parent = head_pivot
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.22, 0.01))
        visor = bpy.context.active_object
        visor.scale = (0.26, 0.06, 0.08)
        visor.data.materials.append(trim_mat)
        visor.parent = head_pivot
    elif headwear in ("bowler_hat", "officer_hat"):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.29, depth=0.02, location=(0, 0.02, 0.14), rotation=(math.radians(-6), 0, 0))
        brim = bpy.context.active_object
        brim.data.materials.append(dark_trim)
        brim.parent = head_pivot
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.19, depth=0.14, location=(0, 0.01, 0.21), rotation=(math.radians(-6), 0, 0))
        hw_obj = bpy.context.active_object
        hw_obj.data.materials.append(dark_trim)
        hw_obj.parent = head_pivot
    elif headwear == "cap":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.215, location=(0, -0.005, 0.07))
        hw_obj = bpy.context.active_object
        hw_obj.scale = (0.99, 1.02, 0.62)
        hw_obj.data.materials.append(trim_mat if accent_color else dark_trim)
        hw_obj.parent = head_pivot

    if eye_glow_color:
        eye_mat = make_glow_mat(name + "_EyeGlow", eye_glow_color, strength=6.0)
        for sx in (-0.065, 0.065):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.185, 0.01))
            eye = bpy.context.active_object
            eye.scale = (0.042, 0.02, 0.016)
            eye.data.materials.append(eye_mat)
            eye.parent = head_pivot

    # 5. Garis Aksen Pangkat/Lencana & Prop Tangan
    if accent_color:
        for sx in (-0.28, 0.28):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.0, torso_z + 0.30))
            epaulet = bpy.context.active_object
            epaulet.scale = (0.14, 0.12, 0.025)
            epaulet.data.materials.append(trim_mat)
            epaulet.parent = root

    prop_obj = None
    if prop == "tablet":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.22, 0.34, torso_z + 0.02), rotation=(math.radians(35), 0, math.radians(-15)))
        prop_obj = bpy.context.active_object
        prop_obj.scale = (0.24, 0.32, 0.015)
        prop_obj.data.materials.append(make_hologram_mat(name + "_TabMat", accent_color or (0.05, 0.85, 1.0, 1.0), strength=5.0))
        prop_obj.parent = root
    elif prop == "flashlight":
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.028, depth=0.22, location=(0.28, 0.36, torso_z + 0.16), rotation=(math.radians(90), 0, 0))
        prop_obj = bpy.context.active_object
        prop_obj.data.materials.append(dark_trim)
        prop_obj.parent = root
        # Rotasi X +90 derajat membuat sumbu -Z lampu menunjuk ke +Y (arah hadap karakter)
        bpy.ops.object.light_add(type='SPOT', location=(0.28, 0.50, torso_z + 0.16), rotation=(math.radians(90), 0, 0))
        spot = bpy.context.active_object
        spot.data.energy = 1800
        spot.data.spot_size = math.radians(38)
        spot.data.spot_blend = 0.45
        spot.data.color = (0.85, 0.94, 1.0)
        spot.parent = root

    # 6. Animasi Napas & Langkah Jalan Otomatis
    end_f = bpy.context.scene.frame_end
    if breathing and end_f > 15:
        for f in range(1, end_f + 1, 30):
            pulse = 1.0 + (0.025 if (f // 30) % 2 == 1 else 0.0)
            torso.scale = (1.25 * pulse, 0.76 * pulse, 1.0)
            torso.keyframe_insert(data_path="scale", frame=f)
    if walk_steps > 0 and end_f > 10:
        step_interval = max(8, end_f // (walk_steps * 2))
        for idx, f in enumerate(range(1, end_f + 1, step_interval)):
            swing = math.radians(22) * (1 if idx % 2 == 0 else -1)
            legs["L"].rotation_euler[0] = swing
            legs["R"].rotation_euler[0] = -swing
            legs["L"].keyframe_insert(data_path="rotation_euler", frame=f)
            legs["R"].keyframe_insert(data_path="rotation_euler", frame=f)

    return {
        "root": root, "torso": torso, "pelvis": pelvis, "head": head_pivot,
        "arm_l": arms["L"][0], "forearm_l": arms["L"][1],
        "arm_r": arms["R"][0], "forearm_r": arms["R"][1],
        "leg_l": legs["L"], "leg_r": legs["R"], "headwear": hw_obj, "prop": prop_obj
    }


# ---------------- WORLD-BUILDING & ARCHITECTURAL HELPERS ----------------

def spawn_diorama_stage(size=(5.0, 5.0), thickness=0.35, location=(0, 0, -0.175),
                        base_color=(0.04, 0.05, 0.07, 1.0), trim_color=None):
    """Panggung blok lantai ber-Bevel dengan lis pinggir opsional (cocok untuk diorama maupun interior)."""
    mat = make_weathered_metal("StageFloorMat", base_color, metallic=0.35, rough_min=0.35, rough_max=0.75)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    stage = bpy.context.active_object
    stage.scale = (size[0], size[1], thickness)
    stage.data.materials.append(mat)
    apply_detail_stack(stage, bevel_width=0.025, segments=2)

    if trim_color:
        trim_mat = make_glow_mat("StageTrimGlow", trim_color, strength=3.0)
        for sy in (-size[1] * 0.49, size[1] * 0.49):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1] + sy, location[2] + thickness * 0.45))
            strip = bpy.context.active_object
            strip.scale = (size[0] * 0.98, 0.03, 0.03)
            strip.data.materials.append(trim_mat)
    return stage


def spawn_structural_ribs(count=6, start_y=-1.0, spacing=1.5, width=4.4, height=3.4,
                          rib_thickness=0.16, base_color=(0.04, 0.05, 0.07, 1.0)):
    """Deretan rusuk pilar & balok langit-langit untuk memberi kedalaman perspektif lorong/ruangan."""
    mat = make_weathered_metal("RibSteelMat", base_color, metallic=0.65, rough_min=0.25, rough_max=0.60)
    ribs = []
    for i in range(count):
        y = start_y + i * spacing
        for sx in (-width * 0.5, width * 0.5):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, y, height * 0.5))
            col_obj = bpy.context.active_object
            col_obj.scale = (rib_thickness, rib_thickness * 1.4, height)
            col_obj.data.materials.append(mat)
            apply_detail_stack(col_obj, 0.015)
            ribs.append(col_obj)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y, height))
        beam = bpy.context.active_object
        beam.scale = (width + rib_thickness, rib_thickness * 1.4, rib_thickness * 1.2)
        beam.data.materials.append(mat)
        apply_detail_stack(beam, 0.015)
        ribs.append(beam)
    return ribs


def spawn_industrial_pipes(y_pos=3.2, x_range=(-2.0, 2.0), z_range=(0.2, 2.8), count=5, vertical=True):
    """Pipa-pipa industri dengan cincin sambungan (flange) untuk mengisi detail latar dinding."""
    mat = make_weathered_metal("PipeMetal", (0.07, 0.09, 0.12, 1.0), metallic=0.80, rough_min=0.20, rough_max=0.50)
    pipes = []
    for i in range(count):
        t = i / max(1, count - 1)
        if vertical:
            x = x_range[0] + t * (x_range[1] - x_range[0])
            length = z_range[1] - z_range[0]
            z_mid = (z_range[0] + z_range[1]) * 0.5
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.055, depth=length, location=(x, y_pos, z_mid))
            p = bpy.context.active_object
            p.data.materials.append(mat)
            apply_detail_stack(p, 0.008)
            pipes.append(p)
            for fz in (z_range[0] + 0.4, z_mid, z_range[1] - 0.4):
                bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.075, depth=0.06, location=(x, y_pos, fz))
                fl = bpy.context.active_object
                fl.data.materials.append(mat)
        else:
            z = z_range[0] + t * (z_range[1] - z_range[0])
            length = x_range[1] - x_range[0]
            x_mid = (x_range[0] + x_range[1]) * 0.5
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.05, depth=length,
                                                location=(x_mid, y_pos, z), rotation=(0, math.radians(90), 0))
            p = bpy.context.active_object
            p.data.materials.append(mat)
            apply_detail_stack(p, 0.008)
            pipes.append(p)
    return pipes


def spawn_console_desk(location=(0, 0.8, 0), width=2.2, depth=0.85, height=0.82,
                       screen_color=(0.05, 0.80, 1.0, 1.0), add_clutter=True):
    """Meja konsol/kerja detail dengan layar miring bercahaya, tombol indikator, dan properti mikro."""
    desk_mat = make_weathered_metal("ConsoleBody", (0.045, 0.055, 0.075, 1.0), metallic=0.55)
    scr_mat = make_hologram_mat("ConsoleScreen", screen_color, strength=4.5)
    led_mat = make_glow_mat("ConsoleLED", screen_color, strength=6.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1], location[2] + height * 0.5))
    body = bpy.context.active_object
    body.scale = (width, depth, height)
    body.data.materials.append(desk_mat)
    apply_detail_stack(body, 0.02)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1] + 0.08, location[2] + height + 0.16),
                                    rotation=(math.radians(58), 0, 0))
    screen = bpy.context.active_object
    screen.scale = (width * 0.62, 0.36, 0.015)
    screen.data.materials.append(scr_mat)

    if add_clutter:
        for i in range(6):
            bx = location[0] - 0.55 + i * 0.14
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, location[1] - 0.22, location[2] + height + 0.015))
            btn = bpy.context.active_object
            btn.scale = (0.06, 0.04, 0.02)
            btn.data.materials.append(led_mat if i % 2 == 0 else desk_mat)
    return body, screen


def spawn_observation_window(y_pos=3.4, width=4.6, height=2.5, z_bottom=0.4):
    """Bingkai jendela panorama raksasa bersekat logam + kaca tipis untuk komposisi siluet belakang."""
    frame_mat = make_weathered_metal("WinFrame", (0.03, 0.035, 0.045, 1.0), metallic=0.7)
    glass_mat = make_glass_mat("WinGlass", (0.5, 0.8, 0.95, 0.12))
    z_mid = z_bottom + height * 0.5

    for sz in (z_bottom, z_bottom + height):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y_pos, sz))
        bar = bpy.context.active_object
        bar.scale = (width + 0.2, 0.18, 0.14)
        bar.data.materials.append(frame_mat)
        apply_detail_stack(bar, 0.015)

    for mx in (-width * 0.5, -width * 0.18, width * 0.18, width * 0.5):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(mx, y_pos, z_mid))
        mullion = bpy.context.active_object
        mullion.scale = (0.10, 0.16, height)
        mullion.data.materials.append(frame_mat)
        apply_detail_stack(mullion, 0.012)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, y_pos + 0.02, z_mid), rotation=(math.radians(90), 0, 0))
    glass = bpy.context.active_object
    glass.scale = (width, height, 1.0)
    glass.data.materials.append(glass_mat)
    return glass


def spawn_atmospheric_particles(count=45, bounds=((-2.5, 2.5), (-1.5, 3.5), (0.2, 3.2)),
                                color=(0.45, 0.85, 1.0, 1.0), size=0.016, drift=(0.05, 0.10, 0.35), seed=42):
    """Partikel debu/spora/bara melayang halus di dalam kabut volumetrik."""
    random.seed(seed)
    p_mat = make_glow_mat("DustParticleMat", color, strength=4.5)
    end_f = bpy.context.scene.frame_end
    particles = []
    for _ in range(count):
        sx = random.uniform(*bounds[0])
        sy = random.uniform(*bounds[1])
        sz = random.uniform(*bounds[2])
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size * random.uniform(0.6, 1.4), location=(sx, sy, sz))
        pt = bpy.context.active_object
        pt.data.materials.append(p_mat)
        pt.keyframe_insert(data_path="location", frame=1)
        pt.location = (
            sx + drift[0] * random.uniform(0.5, 1.5),
            sy + drift[1] * random.uniform(0.5, 1.5),
            sz + drift[2] * random.uniform(0.5, 1.5),
        )
        pt.keyframe_insert(data_path="location", frame=end_f)
        particles.append(pt)
    return particles


def setup_mood_lighting(mood="abyssal_void", key_energy=1100, rim_energy=2200, fill_energy=280):
    """Pencahayaan 3 titik otomatis mengikuti palet mood untuk membentuk siluet & kilap bevel."""
    preset = MOOD_PRESETS.get(mood, MOOD_PRESETS["abyssal_void"])
    bpy.ops.object.light_add(type='AREA', location=(-2.4, -2.8, 3.0))
    key = bpy.context.active_object
    key.data.color = preset["key_color"]
    key.data.energy = key_energy
    key.data.size = 2.2

    bpy.ops.object.light_add(type='AREA', location=(0.0, 3.6, 2.6))
    rim = bpy.context.active_object
    rim.data.color = preset["rim_color"]
    rim.data.energy = rim_energy
    rim.data.size = 2.8

    bpy.ops.object.light_add(type='POINT', location=(2.6, -1.8, 1.2))
    fill = bpy.context.active_object
    fill.data.color = preset["fill_color"]
    fill.data.energy = fill_energy
    return key, rim, fill


def add_dramatic_spotlight(location=(0, 0, 4.2), target_loc=(0, 0, 0), color=(1.0, 0.75, 0.40),
                           energy=2800, spot_deg=36, flicker=False, fade_in_frames=None, fade_out_frames=None):
    """Lampu sorot panggung dramatis dengan opsi kedip halus (flicker) atau fade-in/out."""
    bpy.ops.object.light_add(type='SPOT', location=location)
    spot = bpy.context.active_object
    spot.data.color = color
    spot.data.energy = energy
    spot.data.spot_size = math.radians(spot_deg)
    spot.data.spot_blend = 0.45

    tgt = bpy.data.objects.new("SpotTarget", None)
    tgt.location = target_loc
    bpy.context.scene.collection.objects.link(tgt)
    c = spot.constraints.new(type='TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'

    if fade_in_frames:
        f0, f1 = fade_in_frames
        spot.data.energy = 0.0
        spot.data.keyframe_insert(data_path="energy", frame=f0)
        spot.data.energy = energy
        spot.data.keyframe_insert(data_path="energy", frame=f1)
    if fade_out_frames:
        f0, f1 = fade_out_frames
        spot.data.energy = energy
        spot.data.keyframe_insert(data_path="energy", frame=f0)
        spot.data.energy = 0.0
        spot.data.keyframe_insert(data_path="energy", frame=f1)
    if flicker:
        spot.data.keyframe_insert(data_path="energy", frame=1)
        for fc in spot.data.animation_data.action.fcurves:
            mod = fc.modifiers.new(type='NOISE')
            mod.scale = 6.0
            mod.strength = energy * 0.25
    return spot


def setup_camera(cam_loc=(0, -4, 1.5), target_loc=(0, 0, 1.0), lens=35,
                 shake_strength=0.0, dof_focus_dist=None, dof_fstop=2.8):
    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.active_object
    cam.data.lens = lens
    cam.data.clip_end = 500.0
    bpy.context.scene.camera = cam

    if dof_focus_dist is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = dof_focus_dist
        cam.data.dof.aperture_fstop = dof_fstop

    target = bpy.data.objects.new("CamTarget", None)
    target.location = target_loc
    bpy.context.scene.collection.objects.link(target)

    track = cam.constraints.new(type='TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    if shake_strength > 0:
        cam.keyframe_insert(data_path="location", frame=1)
        for fcurve in cam.animation_data.action.fcurves:
            mod = fcurve.modifiers.new(type='NOISE')
            mod.scale = 12.0
            mod.strength = shake_strength
    return cam, target


def animate_camera_move(cam, target, cam_start, cam_end, target_start=None, target_end=None,
                        frame_start=1, frame_end=None):
    """Gerakan kamera halus (dolly/orbit/crane) dengan kurva Bezier dari awal hingga akhir scene."""
    if frame_end is None:
        frame_end = bpy.context.scene.frame_end
    cam.location = cam_start
    cam.keyframe_insert(data_path="location", frame=frame_start)
    cam.location = cam_end
    cam.keyframe_insert(data_path="location", frame=frame_end)

    if target_start is not None and target_end is not None:
        target.location = target_start
        target.keyframe_insert(data_path="location", frame=frame_start)
        target.location = target_end
        target.keyframe_insert(data_path="location", frame=frame_end)


# =====================================================================
# NULL HORIZON - UTILITAS ANIMASI REUSABLE
# =====================================================================

def _set_interp(obj, data_path=None, mode='LINEAR'):
    anim = obj.animation_data
    if anim is None or anim.action is None:
        return
    for fc in anim.action.fcurves:
        if data_path is None or fc.data_path == data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def animate_spin(obj, axis=2, turns=1.0, frame_start=1, frame_end=None, linear=True):
    """Putar objek/empty pada sumbu (0=X, 1=Y, 2=Z) sebanyak 'turns' putaran (negatif = arah sebaliknya)."""
    if frame_end is None:
        frame_end = bpy.context.scene.frame_end
    start = obj.rotation_euler[axis]
    obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame_start)
    obj.rotation_euler[axis] = start + turns * 2.0 * math.pi
    obj.keyframe_insert(data_path="rotation_euler", index=axis, frame=frame_end)
    obj.rotation_euler[axis] = start
    if linear:
        _set_interp(obj, "rotation_euler", 'LINEAR')


def animate_blink(obj, period_frames=30, frame_start=1, frame_end=None, off_scale=0.001):
    """Kedip lampu navigasi lewat keyframe scale konstan (on/off)."""
    if frame_end is None:
        frame_end = bpy.context.scene.frame_end
    base = tuple(obj.scale)
    state = True
    for f in range(frame_start, frame_end + 1, max(1, int(period_frames))):
        s = 1.0 if state else off_scale
        obj.scale = (base[0] * s, base[1] * s, base[2] * s)
        obj.keyframe_insert(data_path="scale", frame=f)
        state = not state
    obj.scale = base
    _set_interp(obj, "scale", 'CONSTANT')


def flicker_emission(mat, frame_start=1, frame_end=None, low=0.4, high=1.0, step=2, seed=3):
    """Kedip acak kekuatan Emission pada material glow/hologram (sinyal rusak, lampu sekarat)."""
    if frame_end is None:
        frame_end = bpy.context.scene.frame_end
    em = mat.node_tree.nodes.get("Emission")
    if em is None:
        return
    random.seed(seed)
    base = em.inputs["Strength"].default_value
    for f in range(frame_start, frame_end + 1, max(1, int(step))):
        em.inputs["Strength"].default_value = base * random.uniform(low, high)
        em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
    em.inputs["Strength"].default_value = base


def animate_glow(mat, strength_start, strength_end, frame_start, frame_end):
    """Fade kekuatan Emission suatu material dari nilai awal ke nilai akhir."""
    em = mat.node_tree.nodes.get("Emission")
    if em is None:
        return
    em.inputs["Strength"].default_value = strength_start
    em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame_start)
    em.inputs["Strength"].default_value = strength_end
    em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame_end)


def add_shake_burst(obj, frame_start, frame_end, amplitude=0.05, seed=7):
    """Guncangan infrasound terukur pada kamera/objek. Panggil SETELAH animate_camera_move."""
    scene = bpy.context.scene
    random.seed(seed)
    frames = list(range(int(frame_start), int(frame_end) + 1))
    bases = []
    for f in frames:
        scene.frame_set(f)
        bases.append(obj.location.copy())
    n = max(1, len(frames) - 1)
    for i, f in enumerate(frames):
        envelope = math.sin(math.pi * i / n) if n > 0 else 1.0
        off = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * amplitude * envelope
        obj.location = bases[i] + off
        obj.keyframe_insert(data_path="location", frame=f)
    scene.frame_set(scene.frame_start)


def animate_mood_transition(lights, from_mood, to_mood, frame_start, frame_end):
    """Transisi halus fog + langit + warna lampu (key, rim, fill) antar mood, mis. abyssal_void -> crimson_alert."""
    a = MOOD_PRESETS.get(from_mood, MOOD_PRESETS["abyssal_void"])
    b = MOOD_PRESETS.get(to_mood, MOOD_PRESETS["crimson_alert"])
    world = bpy.context.scene.world
    if world is not None and world.node_tree is not None:
        nodes = world.node_tree.nodes
        vol = nodes.get("FogVolume")
        if vol is not None:
            vol.inputs["Color"].default_value = a["fog_color"]
            vol.inputs["Color"].keyframe_insert(data_path="default_value", frame=frame_start)
            vol.inputs["Density"].default_value = a["fog_density"]
            vol.inputs["Density"].keyframe_insert(data_path="default_value", frame=frame_start)
            vol.inputs["Color"].default_value = b["fog_color"]
            vol.inputs["Color"].keyframe_insert(data_path="default_value", frame=frame_end)
            vol.inputs["Density"].default_value = b["fog_density"]
            vol.inputs["Density"].keyframe_insert(data_path="default_value", frame=frame_end)
        ramp = nodes.get("SkyRamp")
        if ramp is not None:
            try:
                for idx, key in ((0, "bg_bottom"), (1, "bg_top")):
                    el = ramp.color_ramp.elements[idx]
                    el.color = a[key]
                    el.keyframe_insert(data_path="color", frame=frame_start)
                    el.color = b[key]
                    el.keyframe_insert(data_path="color", frame=frame_end)
            except Exception:
                pass
    if lights:
        for light, key in zip(lights, ("key_color", "rim_color", "fill_color")):
            light.data.color = a[key]
            light.data.keyframe_insert(data_path="color", frame=frame_start)
            light.data.color = b[key]
            light.data.keyframe_insert(data_path="color", frame=frame_end)


def animate_sujud(char, frame_start, frame_end, depth=1.0):
    """
    Animasi sujud dari pose 'kneeling': torso membungkuk, kepala turun ke lantai, lengan menumpu ke depan.
    Angka diposisikan untuk karakter pose='kneeling' (menghadap +Y). Ubah 'depth' (0-1) untuk sujud parsial.
    """
    d = max(0.0, min(1.0, depth))

    def key(obj, loc=None, rot_deg=None, f=1):
        if loc is not None:
            obj.location = loc
            obj.keyframe_insert(data_path="location", frame=f)
        if rot_deg is not None:
            obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)

    def lerp3(a, b, t):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

    torso, head = char["torso"], char["head"]
    t_loc0, t_rot0 = tuple(torso.location), tuple(math.degrees(a) for a in torso.rotation_euler)
    h_loc0, h_rot0 = tuple(head.location), tuple(math.degrees(a) for a in head.rotation_euler)
    key(torso, t_loc0, t_rot0, frame_start)
    key(head, h_loc0, h_rot0, frame_start)
    key(torso, lerp3(t_loc0, (0.0, 0.30, 0.42), d), lerp3(t_rot0, (-98.0, 0.0, 0.0), d), frame_end)
    key(head, lerp3(h_loc0, (0.0, 0.80, 0.26), d), lerp3(h_rot0, (-38.0, 0.0, 0.0), d), frame_end)

    for side, s in (("l", -1), ("r", 1)):
        ua, fa = char["arm_" + side], char["forearm_" + side]
        ua_loc0, ua_rot0 = tuple(ua.location), tuple(math.degrees(a) for a in ua.rotation_euler)
        fa_loc0, fa_rot0 = tuple(fa.location), tuple(math.degrees(a) for a in fa.rotation_euler)
        key(ua, ua_loc0, ua_rot0, frame_start)
        key(fa, fa_loc0, fa_rot0, frame_start)
        key(ua, lerp3(ua_loc0, (s * 0.34, 0.72, 0.12), d), lerp3(ua_rot0, (-90.0, 0.0, 0.0), d), frame_end)
        key(fa, lerp3(fa_loc0, (s * 0.30, 0.95, 0.07), d), lerp3(fa_rot0, (-90.0, 0.0, 0.0), d), frame_end)


# =====================================================================
# NULL HORIZON - ASET KHUSUS SERI
# =====================================================================

def spawn_acheron_station(location=(0, 0, 0), scale=1.0, ring_radius=2.2, spin_turns=0.12,
                          tilt_deg=(68, 0, 18), nav_blink=True, hull_color=(0.07, 0.09, 0.12, 1.0)):
    """Stasiun Acheron: inti reaktor + cincin habitat low-poly ber-Bevel + lampu navigasi cyan/merah."""
    root = bpy.data.objects.new("AcheronStation_Root", None)
    root.location = location
    root.rotation_euler = tuple(math.radians(a) for a in tilt_deg)
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)

    hull_mat = make_weathered_metal("AcheronHull", hull_color, metallic=0.80, rough_min=0.22, rough_max=0.62)
    core_mat = make_glow_mat("AcheronCore", (0.10, 0.85, 1.0, 1.0), strength=9.0)
    cyan_mat = make_glow_mat("AcheronNavCyan", (0.10, 0.90, 1.0, 1.0), strength=10.0)
    red_mat = make_glow_mat("AcheronNavRed", (1.0, 0.05, 0.05, 1.0), strength=10.0)
    window_mat = make_glow_mat("AcheronPorthole", (1.0, 0.72, 0.30, 1.0), strength=3.0)

    # Inti reaktor + tiang pusat
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.38, depth=1.9, location=(0, 0, 0))
    spine = bpy.context.active_object
    spine.data.materials.append(hull_mat)
    apply_detail_stack(spine, 0.02)
    spine.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.30, location=(0, 0, 0))
    reactor = bpy.context.active_object
    reactor.data.materials.append(core_mat)
    reactor.parent = root

    # Antena atas + lampu merah
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=0.9, location=(0, 0, 1.35))
    mast = bpy.context.active_object
    mast.data.materials.append(hull_mat)
    mast.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07, location=(0, 0, 1.82))
    nav_top = bpy.context.active_object
    nav_top.data.materials.append(red_mat)
    nav_top.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07, location=(0, 0, -1.0))
    nav_bottom = bpy.context.active_object
    nav_bottom.data.materials.append(red_mat)
    nav_bottom.parent = root

    # Cincin habitat berputar
    ring_pivot = bpy.data.objects.new("AcheronRingPivot", None)
    ring_pivot.parent = root
    bpy.context.scene.collection.objects.link(ring_pivot)

    bpy.ops.mesh.primitive_torus_add(major_radius=ring_radius, minor_radius=0.13,
                                     major_segments=40, minor_segments=8, location=(0, 0, 0))
    ring = bpy.context.active_object
    ring.data.materials.append(hull_mat)
    apply_detail_stack(ring, 0.01, segments=1)
    ring.parent = ring_pivot

    nav_lights = [nav_top, nav_bottom]
    for i in range(4):
        a = i * math.pi * 0.5 + math.radians(20)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05, depth=ring_radius,
                                            location=(math.cos(a) * ring_radius * 0.5, math.sin(a) * ring_radius * 0.5, 0),
                                            rotation=(0, math.radians(90), a))
        spoke = bpy.context.active_object
        spoke.data.materials.append(hull_mat)
        apply_detail_stack(spoke, 0.006, segments=1)
        spoke.parent = ring_pivot

    for i in range(6):
        a = i * math.pi / 3.0
        px, py = math.cos(a) * ring_radius, math.sin(a) * ring_radius
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, 0), rotation=(0, 0, a))
        mod = bpy.context.active_object
        mod.scale = (0.30, 0.55, 0.34)
        mod.data.materials.append(hull_mat)
        apply_detail_stack(mod, 0.02)
        mod.parent = ring_pivot

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px * 1.0, py * 1.0, 0.19))
        port = bpy.context.active_object
        port.scale = (0.12, 0.12, 0.02)
        port.rotation_euler = (0, 0, a)
        port.data.materials.append(window_mat)
        port.parent = ring_pivot

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.055,
                                             location=(math.cos(a) * (ring_radius + 0.30), math.sin(a) * (ring_radius + 0.30), 0))
        lamp = bpy.context.active_object
        lamp.data.materials.append(cyan_mat if i % 2 == 0 else red_mat)
        lamp.parent = ring_pivot
        nav_lights.append(lamp)

    end_f = bpy.context.scene.frame_end
    if spin_turns:
        animate_spin(ring_pivot, axis=2, turns=spin_turns, frame_start=1, frame_end=end_f)
    if nav_blink:
        for idx, lamp in enumerate(nav_lights):
            animate_blink(lamp, period_frames=24 + (idx % 3) * 8, frame_start=1 + idx * 3, frame_end=end_f)

    return {"root": root, "ring_pivot": ring_pivot, "ring": ring, "reactor": reactor,
            "nav_lights": nav_lights, "core_mat": core_mat, "hull_mat": hull_mat}


def spawn_acheron_interior(width=4.6, height=3.2, window_y=3.4, depth_start=-3.0,
                           trim_color=(0.10, 0.80, 1.0, 1.0), rib_count=5, rib_spacing=1.0,
                           add_ceiling=True, add_pipes=True):
    """Kabin observasi Acheron: lantai ber-Bevel, rusuk pilar, pipa industri, panel dinding, & jendela raksasa."""
    parts = {}
    floor_y1 = window_y + 0.15
    size_y = floor_y1 - depth_start
    center_y = (depth_start + floor_y1) * 0.5
    parts["floor"] = spawn_diorama_stage(size=(width, size_y), location=(0, center_y, -0.175), trim_color=trim_color)
    parts["ribs"] = spawn_structural_ribs(count=rib_count, start_y=-1.0, spacing=rib_spacing, width=width, height=height)
    parts["window"] = spawn_observation_window(y_pos=window_y, width=width - 0.2, height=2.5, z_bottom=0.4)

    wall_mat = make_weathered_metal("InteriorWall", (0.035, 0.045, 0.06, 1.0), metallic=0.60, rough_min=0.30, rough_max=0.70)
    panels = []
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, window_y, 0.2))
    sill = bpy.context.active_object
    sill.scale = (width + 0.2, 0.32, 0.4)
    sill.data.materials.append(wall_mat)
    apply_detail_stack(sill, 0.02)
    panels.append(sill)

    header_z = (2.9 + height) * 0.5
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, window_y, header_z))
    header = bpy.context.active_object
    header.scale = (width + 0.2, 0.32, max(0.2, height - 2.9 + 0.2))
    header.data.materials.append(wall_mat)
    apply_detail_stack(header, 0.02)
    panels.append(header)

    for sx in (-width * 0.5 - 0.1, width * 0.5 + 0.1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, center_y, height * 0.5))
        side = bpy.context.active_object
        side.scale = (0.12, size_y, height)
        side.data.materials.append(wall_mat)
        apply_detail_stack(side, 0.015)
        panels.append(side)

    if add_ceiling:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, center_y, height + 0.12))
        ceil = bpy.context.active_object
        ceil.scale = (width + 0.4, size_y, 0.12)
        ceil.data.materials.append(wall_mat)
        apply_detail_stack(ceil, 0.015)
        panels.append(ceil)
    parts["panels"] = panels

    if add_pipes:
        pipes = []
        pipes += spawn_industrial_pipes(y_pos=window_y - 0.30, x_range=(-width * 0.5 + 0.25, -width * 0.5 + 0.75),
                                        z_range=(0.4, height - 0.1), count=3, vertical=True)
        pipes += spawn_industrial_pipes(y_pos=window_y - 0.30, x_range=(width * 0.5 - 0.75, width * 0.5 - 0.25),
                                        z_range=(0.4, height - 0.1), count=3, vertical=True)
        pipes += spawn_industrial_pipes(y_pos=window_y - 0.55, x_range=(-width * 0.5, width * 0.5),
                                        z_range=(height - 0.45, height - 0.15), count=3, vertical=False)
        parts["pipes"] = pipes
    return parts


def spawn_qibla_projector(location=(0, 1.8, 0.0), radius=0.42, needle_length=0.95,
                          holo_color=(0.05, 0.85, 1.0, 1.0), gold_color=(1.0, 0.72, 0.20, 1.0),
                          spin_rings=True, name="QiblaProjector"):
    """
    Proyektor hologram bola ruang-waktu: bola scanline cyan, 2 cincin koordinat, jarum emas 2-segmen.
    Kunci dictionary: needle_pivot (putar/arahkan), kink (tekuk), rings, sphere, holo_mat, gold_mat.
    """
    root = bpy.data.objects.new(name + "_Root", None)
    root.location = location
    bpy.context.scene.collection.objects.link(root)

    base_mat = make_weathered_metal(name + "_Base", (0.045, 0.055, 0.075, 1.0), metallic=0.70)
    holo_mat = make_hologram_mat(name + "_Holo", holo_color, strength=4.0, scanline_scale=38.0)
    ring_mat = make_glow_mat(name + "_Ring", holo_color, strength=7.0)
    gold_mat = make_glow_mat(name + "_Gold", gold_color, strength=10.0)

    zc = 0.22 + radius

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.30, depth=0.10, location=(0, 0, 0.05))
    base = bpy.context.active_object
    base.data.materials.append(base_mat)
    apply_detail_stack(base, 0.012)
    base.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.20, depth=0.06, location=(0, 0, 0.13))
    emitter = bpy.context.active_object
    emitter.data.materials.append(ring_mat)
    emitter.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=radius, location=(0, 0, zc))
    sphere = bpy.context.active_object
    sphere.data.materials.append(holo_mat)
    sphere.parent = root

    rings = []
    for idx, (tilt, ring_scale) in enumerate(((90.0, 1.22), (58.0, 1.36))):
        pivot = bpy.data.objects.new(name + "_RingPivot" + str(idx), None)
        pivot.location = (0, 0, zc)
        pivot.parent = root
        bpy.context.scene.collection.objects.link(pivot)
        bpy.ops.mesh.primitive_torus_add(major_radius=radius * ring_scale, minor_radius=0.008,
                                         major_segments=48, minor_segments=6, location=(0, 0, 0),
                                         rotation=(math.radians(tilt), 0, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(ring_mat)
        ring.parent = pivot
        rings.append(pivot)
        if spin_rings:
            animate_spin(pivot, axis=2, turns=(2.0 if idx == 0 else -3.0))

    bpy.ops.mesh.primitive_torus_add(major_radius=radius * 1.12, minor_radius=0.006,
                                     major_segments=48, minor_segments=6, location=(0, 0, zc))
    equator = bpy.context.active_object
    equator.data.materials.append(ring_mat)
    equator.parent = root

    # Jarum kiblat emas 2-segmen (menunjuk +Y secara default)
    needle_pivot = bpy.data.objects.new(name + "_NeedlePivot", None)
    needle_pivot.location = (0, 0, zc)
    needle_pivot.parent = root
    bpy.context.scene.collection.objects.link(needle_pivot)

    half = needle_length * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.012, depth=half,
                                        location=(0, half * 0.5, 0), rotation=(math.radians(90), 0, 0))
    seg1 = bpy.context.active_object
    seg1.data.materials.append(gold_mat)
    seg1.parent = needle_pivot

    kink = bpy.data.objects.new(name + "_NeedleKink", None)
    kink.location = (0, half, 0)
    kink.parent = needle_pivot
    bpy.context.scene.collection.objects.link(kink)

    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.012, depth=half,
                                        location=(0, half * 0.5, 0), rotation=(math.radians(90), 0, 0))
    seg2 = bpy.context.active_object
    seg2.data.materials.append(gold_mat)
    seg2.parent = kink

    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.034, radius2=0.0, depth=0.10,
                                    location=(0, half + 0.05, 0), rotation=(math.radians(-90), 0, 0))
    tip = bpy.context.active_object
    tip.data.materials.append(gold_mat)
    tip.parent = kink

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=(0, 0, 0))
    hub = bpy.context.active_object
    hub.data.materials.append(gold_mat)
    hub.parent = needle_pivot

    return {"root": root, "base": base, "sphere": sphere, "rings": rings, "needle_pivot": needle_pivot,
            "kink": kink, "needle_parts": [seg1, seg2, tip, hub], "holo_mat": holo_mat,
            "gold_mat": gold_mat, "ring_mat": ring_mat}


def animate_qibla_bend(proj, frame_start, frame_end, pitch_deg=-90.0, kink_deg=-38.0, yaw_deg=14.0):
    """Jarum kiblat melengkung patah: seluruh jarum menukik (pitch negatif = ke bawah) + tekukan di sendi."""
    np_, kk = proj["needle_pivot"], proj["kink"]
    np_.keyframe_insert(data_path="rotation_euler", frame=frame_start)
    kk.keyframe_insert(data_path="rotation_euler", frame=frame_start)
    kk.rotation_euler = (math.radians(kink_deg), 0, math.radians(yaw_deg))
    kk.keyframe_insert(data_path="rotation_euler", frame=int(frame_start + (frame_end - frame_start) * 0.45))
    np_.rotation_euler = (math.radians(pitch_deg), np_.rotation_euler[1], np_.rotation_euler[2])
    np_.keyframe_insert(data_path="rotation_euler", frame=frame_end)
    kk.rotation_euler = (math.radians(kink_deg * 0.4), 0, math.radians(yaw_deg * 0.4))
    kk.keyframe_insert(data_path="rotation_euler", frame=frame_end)


def spawn_prayer_mat(location=(0, 0.2, 0.0), size=(0.85, 1.55), rot_z_deg=0,
                     glow_color=(1.0, 0.75, 0.35, 1.0), fabric_color=(0.03, 0.05, 0.07, 1.0),
                     name="PrayerMat"):
    """Sajadah sci-fi minimalis dengan lis tepi bercahaya lembut. Ujung +Y = arah kepala (mihrab)."""
    root = bpy.data.objects.new(name + "_Root", None)
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rot_z_deg))
    bpy.context.scene.collection.objects.link(root)

    fabric = make_pbr_mat(name + "_Fabric", fabric_color, roughness=0.88, metallic=0.0)
    glow = make_glow_mat(name + "_Trim", glow_color, strength=2.4)
    soft = make_glow_mat(name + "_Mihrab", glow_color, strength=1.4)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.011))
    slab = bpy.context.active_object
    slab.scale = (size[0], size[1], 0.022)
    slab.data.materials.append(fabric)
    apply_detail_stack(slab, 0.006, segments=1)
    slab.parent = root

    strips = []
    for sx in (-(size[0] * 0.5 - 0.03), size[0] * 0.5 - 0.03):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0, 0.025))
        s = bpy.context.active_object
        s.scale = (0.016, size[1] - 0.06, 0.010)
        s.data.materials.append(glow)
        s.parent = root
        strips.append(s)
    for sy in (-(size[1] * 0.5 - 0.03), size[1] * 0.5 - 0.03):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, sy, 0.025))
        s = bpy.context.active_object
        s.scale = (size[0] - 0.06, 0.016, 0.010)
        s.data.materials.append(glow)
        s.parent = root
        strips.append(s)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, size[1] * 0.30, 0.024),
                                    rotation=(0, 0, math.radians(45)))
    mihrab = bpy.context.active_object
    mihrab.scale = (0.16, 0.16, 0.006)
    mihrab.data.materials.append(soft)
    mihrab.parent = root

    return {"root": root, "slab": slab, "strips": strips, "mihrab": mihrab, "glow_mat": glow}


def make_organic_flesh_mat(name, base_a=(0.012, 0.010, 0.020, 1.0), base_b=(0.065, 0.045, 0.085, 1.0),
                           vein_color=(0.05, 0.55, 0.65, 1.0), vein_strength=0.9,
                           noise_scale=0.45, vein_scale=0.9, bump_strength=0.7):
    """Material kulit kosmik purba: noise gelap-violet, urat bercahaya (Voronoi edge), bump basah."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Metallic"].default_value = 0.05

    tex_coord = nodes.new("ShaderNodeTexCoord")
    noise_a = nodes.new("ShaderNodeTexNoise")
    noise_a.inputs["Scale"].default_value = noise_scale
    noise_a.inputs["Detail"].default_value = 8.0
    noise_a.inputs["Roughness"].default_value = 0.65

    ramp_a = nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.30
    ramp_a.color_ramp.elements[0].color = base_a
    ramp_a.color_ramp.elements[1].position = 0.75
    ramp_a.color_ramp.elements[1].color = base_b

    voro = nodes.new("ShaderNodeTexVoronoi")
    voro.feature = 'DISTANCE_TO_EDGE'
    voro.inputs["Scale"].default_value = vein_scale
    ramp_v = nodes.new("ShaderNodeValToRGB")
    ramp_v.color_ramp.elements[0].position = 0.0
    ramp_v.color_ramp.elements[0].color = vein_color
    ramp_v.color_ramp.elements[1].position = 0.07
    ramp_v.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.08

    links.new(tex_coord.outputs["Object"], noise_a.inputs["Vector"])
    links.new(tex_coord.outputs["Object"], voro.inputs["Vector"])
    links.new(noise_a.outputs["Fac"], ramp_a.inputs["Fac"])
    links.new(ramp_a.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(voro.outputs["Distance"], ramp_v.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        links.new(ramp_v.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = vein_strength
    links.new(noise_a.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def spawn_void_colossus_eye(location=(0, 6.2, 1.5), wall_size=(16.0, 11.0), eye_size=(3.4, 1.7),
                            fold_height=0.7, subdivisions=72, breath_period_sec=2.6,
                            sclera_color=(1.0, 0.45, 0.10, 1.0), vein_color=(0.05, 0.55, 0.65, 1.0),
                            open_frames=None, open_amount=1.0, seed=11, name="VoidColossus"):
    """
    Dinding kulit Entitas di luar kaca observasi + mata kolosal bermata vertikal.
    Kondisi awal: kelopak TERTUTUP & mata tidak menyala. Gunakan open_frames=(f0, f1) atau animate_eye_open().
    """
    scene = bpy.context.scene
    end_f = scene.frame_end
    w, h = eye_size

    root = bpy.data.objects.new(name + "_Root", None)
    root.location = location
    scene.collection.objects.link(root)

    # Dinding organik: grid ber-displacement (lokal Z -> menuju kamera setelah rotasi X +90)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subdivisions, y_subdivisions=subdivisions, size=1.0, location=(0, 0, 0))
    wall = bpy.context.active_object
    wall.name = name + "_Wall"
    me = wall.data
    for v in me.vertices:
        x = v.co.x * wall_size[0]
        y = v.co.y * wall_size[1]
        v.co.x = x
        v.co.y = y
        n1 = noise.noise(Vector((x * 0.30 + seed, y * 0.30, seed * 0.5)))
        n2 = noise.turbulence(Vector((x * 0.80, y * 0.80 + seed, seed)), 3, False)
        folds = abs(math.sin(y * 0.85 + n1 * 2.4))
        r = math.hypot(x, y)
        eye_zone = max(0.0, 1.0 - r / (w * 1.5))
        ring_ridge = math.exp(-((r - w * 0.78) ** 2) / (2.0 * (w * 0.14) ** 2))
        v.co.z = (n1 * 0.9 + n2 * 0.6 + folds * 0.8) * fold_height - eye_zone * fold_height * 1.5 + ring_ridge * fold_height * 0.9
    for poly in me.polygons:
        poly.use_smooth = True
    me.update()
    wall.rotation_euler = (math.radians(90), 0, 0)
    flesh = make_organic_flesh_mat(name + "_Flesh", vein_color=vein_color)
    wall.data.materials.append(flesh)
    wall.parent = root

    # Napas dinding (skala lokal Z = ketebalan lipatan)
    half = max(1, int(round(breath_period_sec * scene.render.fps * 0.5)))
    inhale = True
    for f in range(1, end_f + half + 1, half):
        wall.scale = (1.0, 1.0, 1.0 if not inhale else 1.22)
        wall.keyframe_insert(data_path="scale", frame=min(f, end_f))
        inhale = not inhale
    wall.scale = (1.0, 1.0, 1.0)

    # Bola mata + pupil vertikal
    sclera_mat = make_glow_mat(name + "_Sclera", sclera_color, strength=0.0)
    pupil_mat = make_pbr_mat(name + "_Pupil", (0.0, 0.0, 0.0, 1.0), roughness=0.2, metallic=0.0)
    lid_mat = make_organic_flesh_mat(name + "_Lid", base_a=(0.020, 0.014, 0.026, 1.0),
                                     base_b=(0.090, 0.060, 0.110, 1.0), vein_color=vein_color,
                                     noise_scale=1.2, vein_scale=2.0, bump_strength=0.5)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0.35, 0))
    eyeball = bpy.context.active_object
    eyeball.scale = (w * 0.5, 0.5, h * 0.5)
    eyeball.data.materials.append(sclera_mat)
    eyeball.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(0, -0.12, 0))
    pupil = bpy.context.active_object
    pupil.scale = (w * 0.045, 0.08, h * 0.42)
    pupil.data.materials.append(pupil_mat)
    pupil.parent = root

    closed_up = h * 0.25
    closed_lo = -h * 0.25
    lids = []
    for z0 in (closed_up, closed_lo):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(0, -0.05, z0))
        lid = bpy.context.active_object
        lid.scale = (w * 0.5 * 1.10, 0.42, h * 0.5 * 0.62)
        lid.data.materials.append(lid_mat)
        lid.parent = root
        lids.append(lid)
    lid_upper, lid_lower = lids

    # Lampu merah-oranye dari mata (menyala saat membuka)
    bpy.ops.object.light_add(type='AREA', location=(0, -1.6, 0), rotation=(math.radians(-90), 0, 0))
    eye_light = bpy.context.active_object
    eye_light.data.color = (1.0, 0.25, 0.12)
    eye_light.data.energy = 0.0
    eye_light.data.size = max(w, h)
    eye_light.parent = root

    eye = {"root": root, "wall": wall, "eyeball": eyeball, "pupil": pupil, "lid_upper": lid_upper,
           "lid_lower": lid_lower, "sclera_mat": sclera_mat, "light": eye_light, "w": w, "h": h,
           "closed_z": (closed_up, closed_lo)}
    if open_frames:
        animate_eye_open(eye, open_frames[0], open_frames[1], open_amount=open_amount)
    return eye


def animate_eye_open(eye, frame_start, frame_end, open_amount=1.0, glow_strength=14.0, light_energy=3500.0):
    """Buka kelopak perlahan (0-1), nyalakan sclera + lampu, dan lebarkan pupil vertikal sedikit."""
    h = eye["h"]
    up, lo = eye["lid_upper"], eye["lid_lower"]
    c_up, c_lo = eye["closed_z"]
    a = max(0.0, min(1.0, open_amount))

    for lid, z_closed, z_open in ((up, c_up, c_up + h * 0.72 * a), (lo, c_lo, c_lo - h * 0.62 * a)):
        lid.location = (lid.location.x, lid.location.y, z_closed)
        lid.keyframe_insert(data_path="location", frame=frame_start)
        lid.location = (lid.location.x, lid.location.y, z_open)
        lid.keyframe_insert(data_path="location", frame=frame_end)

    animate_glow(eye["sclera_mat"], 0.0, glow_strength * max(0.25, a), frame_start, frame_end)

    light = eye["light"]
    light.data.energy = 0.0
    light.data.keyframe_insert(data_path="energy", frame=frame_start)
    light.data.energy = light_energy
    light.data.keyframe_insert(data_path="energy", frame=frame_end)

    pupil = eye["pupil"]
    base = tuple(pupil.scale)
    pupil.keyframe_insert(data_path="scale", frame=frame_start)
    pupil.scale = (base[0] * 1.35, base[1], base[2])
    pupil.keyframe_insert(data_path="scale", frame=frame_end)
    pupil.scale = base
# =====================================================================
# NULL HORIZON - PATCH HUMANOID LOW-POLY v2 (menimpa spawn_stylized_crew)
# Proporsi manusia: torso trapesium, bahu, leher, kepala berahang + telinga + hidung,
# lengan tersambung (bahu-siku-tangan), kaki meruncing + sepatu, backpack di punggung.
# Nama bagian, pose, dan kunci dictionary sama dengan versi lama (animate_sujud tetap jalan).
# Konvensi segmen tungkai/lengan: titik pangkal di ujung -Z lokal, ujung bebas di +Z lokal
# (kecuali kaki berdiri yang dibalik: pangkal di +Z).
# =====================================================================
import bmesh
from mathutils import Euler

_LEG_SPECS = ((0.0, 0.098, 0.105), (0.25, 0.088, 0.095), (0.50, 0.058, 0.062),
              (0.72, 0.062, 0.068), (0.93, 0.050, 0.060), (1.0, 0.045, 0.055))
_UPPER_ARM_SPECS = ((0.0, 0.078, 0.080), (0.25, 0.072, 0.072), (0.70, 0.058, 0.060), (1.0, 0.050, 0.052))
_FOREARM_SPECS = ((0.0, 0.052, 0.054), (0.30, 0.058, 0.058), (0.80, 0.044, 0.046), (1.0, 0.040, 0.040))


def _ring_pts(w, d, cy=0.0):
    k = 0.55
    return [(-w * k, cy + d), (w * k, cy + d), (w, cy + d * 0.5), (w, cy - d * 0.5),
            (w * k, cy - d), (-w * k, cy - d), (-w, cy - d * 0.5), (-w, cy + d * 0.5)]


def _lp_finish(name, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        me.materials.append(mat)
    return obj


def _lp_loft(name, rings, mat=None):
    """Bangun badan dari cincin penampang oktagon: rings = [(z, half_w, half_d, center_y), ...]."""
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, z)) for (x, y) in _ring_pts(w, d, cy)] for (z, w, d, cy) in rings]
    n = len(rows[0])
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    return _lp_finish(name, bm, mat)


def _lp_box(name, size, loc, mat, parent=None, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    obj = _lp_finish(name, bm, mat)
    obj.location = loc
    obj.rotation_euler = rot
    obj.parent = parent
    return obj


def _lp_ico(name, radius, loc, mat, parent=None, scale=(1.0, 1.0, 1.0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    obj = _lp_finish(name, bm, mat)
    obj.location = loc
    obj.scale = scale
    obj.parent = parent
    return obj


def _limb_rings(length, specs, flip=False):
    out = []
    for (t, w, d) in specs:
        z = (0.5 - t) * length if flip else (t - 0.5) * length
        out.append((z, w, d, 0.0))
    return out


def _orient_euler(direction, compat=(0.0, 0.0, 0.0)):
    """Euler yang mengarahkan sumbu +Z lokal ke 'direction' (sumbu Y lokal condong ke atas dunia)."""
    d = Vector(direction).normalized()
    ref = Euler(compat, 'XYZ')
    if abs(d.z) > 0.9995:
        e = Euler((math.pi if d.z < 0 else 0.0, 0.0, 0.0), 'XYZ')
        e.make_compatible(ref)
        return e
    return d.to_track_quat('Z', 'Y').to_euler('XYZ', ref)


def _arm_dirs(alpha, beta, phi, psi, s):
    """Arah bahu->siku (u) dan siku->tangan (f). alpha/beta = ayun & tekuk siku ke depan, phi = buka ke samping, psi = rapat ke dalam."""
    a, b = math.radians(alpha), math.radians(alpha + beta)
    p, q = math.radians(phi), math.radians(psi)
    u = Vector((s * math.sin(p), math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p)))
    f = Vector((s * (math.sin(p) - math.sin(q)), math.sin(b) * math.cos(q), -math.cos(b) * math.cos(q)))
    return u.normalized(), f.normalized()


_HUMAN_ARMS = {
    "standing": {"L": (6, 18, 6, 0), "R": (6, 18, 6, 0)},
    "seated": {"L": (25, 70, 8, 10), "R": (25, 70, 8, 10)},
    "typing": {"L": (28, 52, 12, 14), "R": (28, 52, 12, 14)},
    "kneeling": {"L": (15, 35, 6, 8), "R": (15, 35, 6, 8)},
    "pointing": {"L": (6, 18, 6, 0), "R": (80, 10, 8, 0)},
    "defensive": {"L": (50, 80, 20, 25), "R": (50, 80, 20, 25)},
    "hands_behind_back": {"L": (-15, -25, 6, 35), "R": (-15, -25, 6, 35)},
}


def spawn_stylized_crew(name, location=(0, 0, 0), suit_color=(0.10, 0.18, 0.32, 1.0),
                        skin_color=(0.48, 0.32, 0.24, 1.0), hair_color=(0.04, 0.04, 0.05, 1.0),
                        accent_color=None, eye_glow_color=None, pose="standing",
                        headwear="none", prop="none", rot_z_deg=0, breathing=True, walk_steps=0):
    """Humanoid low-poly berproporsi manusia. Menghadap +Y. Mengembalikan dictionary bagian tubuh seperti versi lama."""
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(name + "_Root", None)
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rot_z_deg))
    col.objects.link(root)

    skin_mat = make_pbr_mat(name + "_Skin", skin_color, roughness=0.60, metallic=0.0)
    suit_mat = make_weathered_metal(name + "_Suit", suit_color, metallic=0.18, rough_min=0.35, rough_max=0.65)
    dark_trim = make_pbr_mat(name + "_DarkTrim", (0.03, 0.035, 0.045, 1.0), roughness=0.5, metallic=0.3)
    pack_mat = make_weathered_metal(name + "_Pack", (0.04, 0.045, 0.06, 1.0), metallic=0.6, rough_min=0.3, rough_max=0.6)
    hair_mat = make_pbr_mat(name + "_Hair", hair_color, roughness=0.85, metallic=0.0)
    trim_mat = make_glow_mat(name + "_Accent", accent_color, strength=4.0) if accent_color else suit_mat

    z_hip = 0.42 if pose in ("seated", "kneeling") else 0.78
    if pose == "kneeling":
        torso_tilt = math.radians(-25)
    elif pose in ("seated", "typing"):
        torso_tilt = math.radians(-10)
    elif pose == "defensive":
        torso_tilt = math.radians(6)
    else:
        torso_tilt = 0.0
    if pose == "kneeling":
        torso_y, head_y = 0.10, 0.27
    elif pose in ("seated", "typing"):
        torso_y, head_y = 0.02, 0.08
    else:
        torso_y, head_y = 0.0, 0.0

    # 1. Pinggul
    pelvis = _lp_loft(name + "_Pelvis", [(-0.11, 0.17, 0.115, 0.0), (0.0, 0.20, 0.125, 0.0), (0.11, 0.205, 0.125, 0.0)], dark_trim)
    pelvis.location = (0, 0, z_hip)
    pelvis.parent = root

    # 2. Torso trapesium: dada lebar, pinggang ramping, bahu bersudut
    torso_z = z_hip + 0.36
    torso = _lp_loft(name + "_Torso", [
        (-0.31, 0.200, 0.115, 0.0), (-0.14, 0.190, 0.108, 0.0), (0.02, 0.215, 0.118, 0.0),
        (0.14, 0.265, 0.145, 0.005), (0.25, 0.300, 0.135, 0.0), (0.31, 0.170, 0.100, 0.0)], suit_mat)
    torso.location = (0, torso_y, torso_z)
    torso.rotation_euler = (torso_tilt, 0, 0)
    torso.parent = root

    _lp_box(name + "_Belt", (0.40, 0.25, 0.045), (0, 0, -0.14), dark_trim, torso)
    _lp_box(name + "_Backpack", (0.30, 0.12, 0.34), (0, -0.19, 0.06), pack_mat, torso)
    if accent_color:
        _lp_box(name + "_PackStrip", (0.04, 0.012, 0.22), (0, -0.256, 0.06), trim_mat, torso)
        for sx in (-0.27, 0.27):
            _lp_box(name + "_Epaulet", (0.14, 0.12, 0.025), (sx, 0.0, 0.29), trim_mat, torso)

    # 3. Kaki
    legs = {}
    hips = {}
    leg_len = 0.74
    for side_lbl, s in (("L", -1), ("R", 1)):
        if pose == "seated":
            L = 0.48
            leg = _lp_loft(name + "_Leg" + side_lbl, _limb_rings(L, _LEG_SPECS), dark_trim)
            leg.location = (s * 0.12, 0.24, 0.40)
            leg.rotation_euler = _orient_euler((0, 0.996, 0.087))
            leg.parent = root
            shin = _lp_loft(name + "_Shin" + side_lbl, _limb_rings(0.34, _LEG_SPECS[2:] and _LEG_SPECS), dark_trim)
            shin.location = (s * 0.12, 0.48, 0.23)
            shin.rotation_euler = _orient_euler((0, 0, -1))
            shin.parent = root
            _lp_box(name + "_Shoe" + side_lbl, (0.105, 0.26, 0.07), (s * 0.12, 0.54, 0.035), dark_trim, root)
        elif pose == "kneeling":
            L = 0.46
            leg = _lp_loft(name + "_Leg" + side_lbl, _limb_rings(L, _LEG_SPECS), dark_trim)
            leg.location = (s * 0.13, -0.20, 0.07)
            leg.rotation_euler = _orient_euler((0, -1, 0))
            leg.parent = root
            p0, p1 = Vector((s * 0.13, -0.02, 0.43)), Vector((s * 0.13, 0.03, 0.09))
            thigh = _lp_loft(name + "_Thigh" + side_lbl, _limb_rings((p1 - p0).length, _LEG_SPECS[:4]), dark_trim)
            thigh.location = (p0 + p1) * 0.5
            thigh.rotation_euler = _orient_euler(p1 - p0)
            thigh.parent = root
            _lp_box(name + "_Shoe" + side_lbl, (0.10, 0.07, 0.12), (0, 0, L * 0.5 + 0.04), dark_trim, leg)
        else:
            L = leg_len
            leg = _lp_loft(name + "_Leg" + side_lbl, _limb_rings(L, _LEG_SPECS, flip=True), dark_trim)
            leg.location = (s * 0.12, 0.0, 0.38)
            leg.parent = root
            _lp_box(name + "_Shoe" + side_lbl, (0.105, 0.27, 0.07), (0, 0.05, -L * 0.5 + 0.035), dark_trim, leg)
            hips[side_lbl] = Vector((s * 0.12, 0.0, 0.38 + L * 0.5))
        legs[side_lbl] = leg

    # 4. Leher & kepala
    head_z = (torso_z + 0.42) if pose == "kneeling" else (torso_z + 0.54)
    head_pivot = bpy.data.objects.new(name + "_HeadPivot", None)
    head_pivot.location = (0, head_y, head_z)
    head_pivot.parent = root
    col.objects.link(head_pivot)

    neck = _lp_loft(name + "_Neck", [(-0.27, 0.085, 0.085, -0.01), (-0.10, 0.070, 0.070, -0.005)], skin_mat)
    neck.parent = head_pivot

    head = _lp_loft(name + "_Head", [
        (-0.17, 0.045, 0.050, 0.070), (-0.12, 0.105, 0.110, 0.045), (-0.05, 0.150, 0.160, 0.020),
        (0.02, 0.170, 0.185, 0.0), (0.09, 0.175, 0.190, 0.0), (0.16, 0.150, 0.165, -0.010),
        (0.21, 0.075, 0.085, -0.015)], skin_mat)
    head.parent = head_pivot
    _lp_box(name + "_Nose", (0.035, 0.050, 0.060), (0, 0.205, -0.015), skin_mat, head_pivot)
    for sx in (-0.172, 0.172):
        _lp_box(name + "_Ear", (0.025, 0.045, 0.070), (sx, -0.005, 0.0), skin_mat, head_pivot)

    hair = _lp_loft(name + "_Hair", [
        (-0.05, 0.130, 0.120, -0.070), (0.02, 0.180, 0.165, -0.035), (0.09, 0.185, 0.190, -0.030),
        (0.16, 0.160, 0.175, -0.020), (0.21, 0.085, 0.095, -0.020), (0.235, 0.020, 0.030, -0.020)], hair_mat)
    hair.parent = head_pivot

    hw_obj = None
    eye_y = 0.19
    if headwear == "hood":
        hw_obj = _lp_loft(name + "_Hood", [
            (-0.08, 0.210, 0.200, -0.040), (0.02, 0.235, 0.230, -0.030), (0.12, 0.225, 0.225, -0.030),
            (0.22, 0.170, 0.170, -0.030), (0.29, 0.070, 0.080, -0.030)], suit_mat)
        hw_obj.parent = head_pivot
        eye_y = 0.215
    elif headwear == "helmet":
        hw_obj = _lp_loft(name + "_Helmet", [
            (-0.10, 0.190, 0.200, 0.0), (0.0, 0.235, 0.245, 0.0), (0.12, 0.235, 0.240, 0.0),
            (0.21, 0.180, 0.190, 0.0), (0.27, 0.080, 0.090, 0.0)], suit_mat)
        hw_obj.parent = head_pivot
        _lp_box(name + "_Visor", (0.26, 0.05, 0.075), (0, 0.245, 0.02), trim_mat, head_pivot)
    elif headwear in ("bowler_hat", "officer_hat"):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.27, depth=0.02, location=(0, 0.02, 0.14), rotation=(math.radians(-6), 0, 0))
        brim = bpy.context.active_object
        brim.data.materials.append(dark_trim)
        brim.parent = head_pivot
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.19, depth=0.14, location=(0, 0.01, 0.21), rotation=(math.radians(-6), 0, 0))
        hw_obj = bpy.context.active_object
        hw_obj.data.materials.append(dark_trim)
        hw_obj.parent = head_pivot
        if headwear == "officer_hat":
            _lp_box(name + "_HatVisor", (0.26, 0.12, 0.015), (0, 0.20, 0.145), dark_trim, head_pivot, rot=(math.radians(-10), 0, 0))
    elif headwear == "cap":
        hw_obj = _lp_loft(name + "_Peci", [
            (0.09, 0.192, 0.198, -0.015), (0.12, 0.188, 0.194, -0.015),
            (0.22, 0.165, 0.170, -0.015), (0.24, 0.160, 0.165, -0.015)], trim_mat if accent_color else dark_trim)
        hw_obj.parent = head_pivot

    if eye_glow_color:
        eye_mat = make_glow_mat(name + "_EyeGlow", eye_glow_color, strength=6.0)
        for sx in (-0.065, 0.065):
            _lp_box(name + "_Eye", (0.042, 0.02, 0.016), (sx, eye_y, 0.045), eye_mat, head_pivot)

    # 5. Lengan tersambung: bahu -> siku -> tangan
    arm_cfg = _HUMAN_ARMS.get(pose, _HUMAN_ARMS["standing"])
    compat = (-math.pi / 2, 0.0, 0.0) if pose == "kneeling" else (0.0, 0.0, 0.0)
    L1, L2 = 0.30, 0.28
    arms = {}
    hand_pos = {}
    for side_lbl, s in (("L", -1), ("R", 1)):
        al, be, ph, ps = arm_cfg[side_lbl]
        zl = 0.235
        S = Vector((s * 0.335, torso_y - zl * math.sin(torso_tilt), torso_z + zl * math.cos(torso_tilt)))
        u, f = _arm_dirs(al, be, ph, ps, s)
        E = S + u * L1
        u_arm = _lp_loft(name + "_Arm" + side_lbl, _limb_rings(L1, _UPPER_ARM_SPECS), suit_mat)
        u_arm.location = S + u * (L1 * 0.5)
        u_arm.rotation_euler = _orient_euler(u, compat)
        u_arm.parent = root
        _lp_ico(name + "_Shoulder" + side_lbl, 0.090, (0, 0, -L1 * 0.5 + 0.02), suit_mat, u_arm)

        f_arm = _lp_loft(name + "_Forearm" + side_lbl, _limb_rings(L2, _FOREARM_SPECS), suit_mat)
        f_arm.location = E + f * (L2 * 0.5)
        f_arm.rotation_euler = _orient_euler(f, compat)
        f_arm.parent = root
        _lp_box(name + "_Hand" + side_lbl, (0.085, 0.045, 0.10), (0, 0, L2 * 0.5 + 0.045), skin_mat, f_arm)
        arms[side_lbl] = (u_arm, f_arm)
        hand_pos[side_lbl] = E + f * L2

    # 6. Prop
    prop_obj = None
    if prop == "tablet":
        if pose in ("typing", "seated"):
            tab_loc = hand_pos["L"] + Vector((0.02, 0.10, 0.06))
        else:
            tab_loc = Vector((-0.22, 0.34, torso_z + 0.02))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=tab_loc, rotation=(math.radians(35), 0, math.radians(-15)))
        prop_obj = bpy.context.active_object
        prop_obj.scale = (0.24, 0.32, 0.015)
        prop_obj.data.materials.append(make_hologram_mat(name + "_TabMat", accent_color or (0.05, 0.85, 1.0, 1.0), strength=5.0))
        prop_obj.parent = root
    elif prop == "flashlight":
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=0.22, location=(0.28, 0.36, torso_z + 0.16), rotation=(math.radians(90), 0, 0))
        prop_obj = bpy.context.active_object
        prop_obj.data.materials.append(dark_trim)
        prop_obj.parent = root
        bpy.ops.object.light_add(type='SPOT', location=(0.28, 0.50, torso_z + 0.16), rotation=(math.radians(90), 0, 0))
        spot = bpy.context.active_object
        spot.data.energy = 1800
        spot.data.spot_size = math.radians(38)
        spot.data.spot_blend = 0.45
        spot.data.color = (0.85, 0.94, 1.0)
        spot.parent = root

    # 7. Napas & langkah (kaki berayun dari pinggul)
    end_f = bpy.context.scene.frame_end
    if breathing and end_f > 15:
        for fr in range(1, end_f + 1, 30):
            pulse = 1.0 + (0.025 if (fr // 30) % 2 == 1 else 0.0)
            torso.scale = (pulse, pulse, 1.0)
            torso.keyframe_insert(data_path="scale", frame=fr)
    if walk_steps > 0 and end_f > 10 and hips:
        step_interval = max(8, end_f // (walk_steps * 2))
        for idx, fr in enumerate(range(1, end_f + 1, step_interval)):
            swing = math.radians(22) * (1 if idx % 2 == 0 else -1)
            for lbl, sg in (("L", 1), ("R", -1)):
                th = swing * sg
                hp = hips[lbl]
                legs[lbl].rotation_euler[0] = th
                legs[lbl].location = (hp.x, hp.y + math.sin(th) * leg_len * 0.5, hp.z - math.cos(th) * leg_len * 0.5)
                legs[lbl].keyframe_insert(data_path="rotation_euler", frame=fr)
                legs[lbl].keyframe_insert(data_path="location", frame=fr)

    return {
        "root": root, "torso": torso, "pelvis": pelvis, "head": head_pivot,
        "arm_l": arms["L"][0], "forearm_l": arms["L"][1],
        "arm_r": arms["R"][0], "forearm_r": arms["R"][1],
        "leg_l": legs["L"], "leg_r": legs["R"], "headwear": hw_obj, "prop": prop_obj
    }
    
SMOOTH_VIEW_LEVEL = 1
SMOOTH_RENDER_LEVEL = 2

_lp_loft_raw = _lp_loft

def _lp_loft(name, rings, mat=None):
    obj = _lp_loft_raw(name, rings, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    sub = obj.modifiers.new(name="Subsurf", type='SUBSURF')
    sub.levels = SMOOTH_VIEW_LEVEL
    sub.render_levels = SMOOTH_RENDER_LEVEL
    return obj
