"""
look_kit.py — Unified Look & Asset Helper for 1911 Mona Lisa 3D Documentary.
Every chapter loads this single module so lighting, monochrome materials,
single Museum Crimson accent (#C82829), paper physics, and faceless mannequin
stay 100% consistent across the entire film.
"""

import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

LOOK = {
    "accent_rgb": (0.62, 0.020, 0.024, 1.0),       # Museum Crimson (#C82829 linear)
    "accent_glow_rgb": (0.85, 0.035, 0.040, 1.0),
    "key_color": (1.0, 0.94, 0.86),                # Slightly warm archival key
    "rim_color": (0.76, 0.86, 1.0),                # Cool slate rim
    "world_rgb": (0.002, 0.002, 0.003, 1.0),       # Jet black void
    "exposure": -0.35,                             # Standard view + slight negative exposure
    "res_x": 1920,
    "res_y": 804,                                  # 2.39:1 active band (post adds bars)
    "samples": 64,
}


def enable_metal_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ok = False
    if prefs:
        cprefs = prefs.preferences
        for dev_type in ("METAL", "CUDA", "OPTIX"):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                devs = [d for d in cprefs.devices if d.type == dev_type]
                if devs:
                    for d in cprefs.devices:
                        d.use = (d.type == dev_type)
                    gpu_ok = True
                    break
            except Exception:
                continue
    scene.cycles.device = "GPU" if gpu_ok else "CPU"
    scene.cycles.samples = LOOK["samples"]
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.use_persistent_data = True
    return scene.cycles.device


def new_scene(res_x=None, res_y=None, samples=None, bloom=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    dev = enable_metal_gpu(scene)
    if samples is not None:
        scene.cycles.samples = samples
    scene.render.resolution_x = res_x or LOOK["res_x"]
    scene.render.resolution_y = res_y or LOOK["res_y"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Guardrail: Standard view transform (never AgX which lifts deep blacks to grey)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = LOOK["exposure"]
    scene.view_settings.gamma = 1.0

    # Black world
    world = bpy.data.worlds.new("DocWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = LOOK["world_rgb"]
        bg.inputs["Strength"].default_value = 1.0

    # Compositor: Bloom (FOG_GLOW), NEVER Streaks
    if bloom:
        scene.use_nodes = True
        nt = scene.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        glare.quality = "HIGH"
        glare.threshold = 1.15
        glare.size = 7
        glare.mix = -0.65
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    return scene, dev


def make_matte_mat(name, val=0.08, roughness=0.84, bump_scale=55.0, bump_strength=0.10, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (val, val, val, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = bump_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = max(0.45, roughness - 0.12)
    ramp.inputs["To Max"].default_value = min(0.98, roughness + 0.10)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(texcoord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_accent_mat(name="MuseumCrimson", emission_strength=0.0, roughness=0.78):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = LOOK["accent_rgb"]
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = LOOK["accent_glow_rgb"]
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def dark_floor(size=40.0, grid_scale=1.2, grid_strength=0.045):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    fl = bpy.context.active_object
    fl.name = "DocFloor"
    mat = bpy.data.materials.new("DocFloorMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Brick texture used as clean thin architectural grid
    grid = nt.nodes.new("ShaderNodeTexBrick")
    grid.offset = 0.0
    grid.inputs["Scale"].default_value = grid_scale
    grid.inputs["Mortar Size"].default_value = 0.008
    grid.inputs["Mortar Smooth"].default_value = 0.2
    grid.inputs["Brick Width"].default_value = 1.0
    grid.inputs["Row Height"].default_value = 1.0
    grid.inputs["Color1"].default_value = (0.014, 0.014, 0.016, 1.0)
    grid.inputs["Color2"].default_value = (0.016, 0.016, 0.018, 1.0)
    grid.inputs["Mortar"].default_value = (grid_strength, grid_strength, grid_strength * 1.1, 1.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["To Min"].default_value = 0.62
    rough_map.inputs["To Max"].default_value = 0.88

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tc.outputs["Object"], grid.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(grid.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    fl.data.materials.append(mat)
    return fl


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def studio_light(name, loc, target, energy=120.0, size=1.0, color=None, spot=False, spot_size=0.65, spot_blend=0.45):
    ltype = "SPOT" if spot else "AREA"
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = energy
    ldata.color = color or LOOK["key_color"]
    if spot:
        ldata.spot_size = spot_size
        ldata.spot_blend = spot_blend
        ldata.shadow_soft_size = size * 0.2
    else:
        ldata.size = size
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = Vector(loc)
    point_at(lobj, target)
    # Guardrail: hide lights from camera and glossy rays so no white blobs appear
    lobj.visible_camera = False
    lobj.visible_glossy = False
    return lobj


def make_camera(name, loc, target, lens=50.0, fstop=2.8, clip_end=1000.0):
    cdata = bpy.data.cameras.new(name)
    cdata.lens = lens
    cdata.clip_start = 0.02
    cdata.clip_end = clip_end  # Guardrail: high clip_end
    cdata.dof.use_dof = True
    cdata.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cdata.dof.aperture_fstop = fstop
    cobj = bpy.data.objects.new(name, cdata)
    bpy.context.collection.objects.link(cobj)
    cobj.location = Vector(loc)
    point_at(cobj, target)
    bpy.context.scene.camera = cobj
    return cobj


def paper(scan_path, width=0.45, name="ArchivePaper", loc=(0, 0, 0.004), rot=(0, 0, 0), curl=0.008, torn=True):
    """Turn a real archival scan into a 3D B&W paper object with fiber bump, curl & torn edges."""
    img = bpy.data.images.load(scan_path, check_existing=True)
    aspect = img.size[1] / max(1, img.size[0])
    height = width * aspect

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=28, y_segments=38, size=0.5)
    for v in bm.verts:
        u = v.co.x + 0.5  # 0..1
        w = v.co.y + 0.5  # 0..1
        v.co.x *= width
        v.co.y *= height
        # Subtle organic paper curl + max 1.5mm wave (prevents raking-light black blobs)
        v.co.z = curl * ((u - 0.5) ** 2 * 2.2 + 0.35 * math.sin(w * math.pi * 2.0) * 0.25)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    # Add clean UV map
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            uv_layer.data[loop_idx].uv = (co.x / width + 0.5, co.y / height + 0.5)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot)
    for p in obj.data.polygons:
        p.use_smooth = True

    sol = obj.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness = 0.0012  # 1.2 mm subtle card/newsprint thickness

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"

    # B&W inside material + crisp archival contrast
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.0
    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.inputs["Bright"].default_value = -0.02
    bc.inputs["Contrast"].default_value = 0.25

    # Procedural paper fiber grain for roughness + bump
    fiber = nt.nodes.new("ShaderNodeTexNoise")
    fiber.inputs["Scale"].default_value = 180.0
    fiber.inputs["Detail"].default_value = 10.0
    fiber.inputs["Roughness"].default_value = 0.72

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.74
    rmap.inputs["To Max"].default_value = 0.95

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.001

    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc.inputs["Color"])
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nt.links.new(tc.outputs["UV"], fiber.inputs["Vector"])
    nt.links.new(fiber.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(fiber.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if torn:
        # Random-walk torn edge along bottom/right edges
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        tear_n = nt.nodes.new("ShaderNodeTexNoise")
        tear_n.inputs["Scale"].default_value = 14.0
        tear_n.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["UV"], tear_n.inputs["Vector"])

        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 0.045
        nt.links.new(tear_n.outputs["Fac"], mul.inputs[0])

        cmp_b = nt.nodes.new("ShaderNodeMath")
        cmp_b.operation = "GREATER_THAN"
        nt.links.new(sep.outputs["Y"], cmp_b.inputs[0])
        nt.links.new(mul.outputs["Value"], cmp_b.inputs[1])
        nt.links.new(cmp_b.outputs["Value"], bsdf.inputs["Alpha"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj, width, height


def build_faceless_mannequin(name="Peruggia", loc=(0, 0, 0), yaw_deg=0.0, smock_white=True, crimson_tie=True, walking=True):
    """
    Build a stylized faceless gallery mannequin with a real 16-bone armature
    and armature-space pose preset (safe in headless background Blender).
    Front axis = -Y.
    """
    smock_mat = make_matte_mat(f"{name}_Smock", val=0.58 if smock_white else 0.07, roughness=0.88, bump_scale=85.0, bump_strength=0.12)
    dark_mat = make_matte_mat(f"{name}_Dark", val=0.06, roughness=0.85, bump_scale=60.0, bump_strength=0.10)
    skin_mat = make_matte_mat(f"{name}_Head", val=0.30, roughness=0.78, bump_scale=40.0, bump_strength=0.05)
    tie_mat = make_accent_mat(f"{name}_CrimsonTie", emission_strength=0.15, roughness=0.75)

    # Create 16-bone Armature
    arm_data = bpy.data.armatures.new(f"{name}_Armature")
    arm_obj = bpy.data.objects.new(f"{name}_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    arm_obj.location = Vector(loc)
    arm_obj.rotation_euler = Euler((0, 0, math.radians(yaw_deg)))

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    add_bone("root", (0, 0, 0), (0, 0, 0.15))
    add_bone("hips", (0, 0, 0.92), (0, 0, 1.06), "root")
    add_bone("spine", (0, 0, 1.06), (0, 0, 1.26), "hips")
    add_bone("chest", (0, 0, 1.26), (0, 0, 1.48), "spine")
    add_bone("neck", (0, 0, 1.48), (0, 0, 1.56), "chest")
    add_bone("head", (0, 0, 1.56), (0, 0, 1.78), "neck")

    for side, sgn in (("L", 1), ("R", -1)):
        add_bone(f"shoulder_{side}", (0.04 * sgn, 0, 1.44), (0.21 * sgn, 0, 1.43), "chest")
        add_bone(f"upper_arm_{side}", (0.21 * sgn, 0, 1.43), (0.24 * sgn, 0, 1.13), f"shoulder_{side}")
        add_bone(f"forearm_{side}", (0.24 * sgn, 0, 1.13), (0.25 * sgn, -0.02, 0.86), f"upper_arm_{side}")
        add_bone(f"thigh_{side}", (0.10 * sgn, 0, 0.92), (0.10 * sgn, 0, 0.48), "hips")
        add_bone(f"shin_{side}", (0.10 * sgn, 0, 0.48), (0.10 * sgn, 0, 0.05), f"thigh_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Helper to attach sculpted-feel matte parts cleanly to bones
    def add_part(pname, kind, scale, offset, bone_name, mat, rot=(0, 0, 0)):
        if kind == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=offset)
        elif kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=1.0, location=offset)
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1.0, radius2=0.72, depth=1.0, location=offset)
        p = bpy.context.active_object
        p.name = f"{name}_{pname}"
        p.scale = Vector(scale)
        p.rotation_euler = Euler(rot)
        for poly in p.data.polygons:
            poly.use_smooth = True
        p.data.materials.append(mat)
        # Parent directly to bone for rock-solid headless animation
        p.parent = arm_obj
        p.parent_type = "BONE"
        p.parent_bone = bone_name
        # Offset relative to bone tail in Blender bone-parenting
        b = arm_data.bones[bone_name]
        p.matrix_parent_inverse = (arm_obj.matrix_world @ b.matrix_local).inverted()
        return p

    # Head & neck (faceless gallery mannequin)
    add_part("Head", "sphere", (0.095, 0.11, 0.125), (0, 0, 1.67), "head", skin_mat)
    add_part("Neck", "cyl", (0.048, 0.048, 0.11), (0, 0, 1.52), "neck", skin_mat)

    # White Louvre workman's smock (long tailored coat)
    add_part("ChestSmock", "cone", (0.21, 0.13, 0.44), (0, 0, 1.28), "chest", smock_mat)
    add_part("SkirtSmock", "cone", (0.25, 0.16, 0.48), (0, 0, 0.88), "hips", smock_mat)

    # Persistent Visual Anchor: Museum Crimson Neckerchief / Ribbon
    if crimson_tie:
        add_part("TieCollar", "cyl", (0.075, 0.075, 0.042), (0, -0.01, 1.48), "chest", tie_mat)
        add_part("TieDrop", "cone", (0.032, 0.018, 0.24), (0, -0.13, 1.34), "chest", tie_mat, rot=(0.15, 0, 0))

    # Arms & Legs
    for side, sgn in (("L", 1), ("R", -1)):
        add_part(f"Shoulder_{side}", "sphere", (0.072, 0.072, 0.072), (0.20 * sgn, 0, 1.42), f"upper_arm_{side}", smock_mat)
        add_part(f"UArm_{side}", "cyl", (0.055, 0.055, 0.30), (0.225 * sgn, 0, 1.28), f"upper_arm_{side}", smock_mat)
        add_part(f"FArm_{side}", "cyl", (0.045, 0.045, 0.27), (0.245 * sgn, -0.01, 0.99), f"forearm_{side}", smock_mat)
        add_part(f"Hand_{side}", "sphere", (0.04, 0.048, 0.058), (0.25 * sgn, -0.02, 0.84), f"forearm_{side}", skin_mat)
        add_part(f"Thigh_{side}", "cyl", (0.072, 0.072, 0.44), (0.10 * sgn, 0, 0.70), f"thigh_{side}", dark_mat)
        add_part(f"Shin_{side}", "cyl", (0.052, 0.052, 0.43), (0.10 * sgn, 0, 0.26), f"shin_{side}", dark_mat)
        add_part(f"Shoe_{side}", "sphere", (0.055, 0.115, 0.042), (0.10 * sgn, -0.04, 0.042), f"shin_{side}", dark_mat)

    # Apply walking pose in Pose Mode (armature space)
    if walking:
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm_obj.pose.bones
        pb["spine"].rotation_mode = "XYZ"
        pb["spine"].rotation_euler = Euler((math.radians(5), 0, math.radians(-4)))
        pb["head"].rotation_mode = "XYZ"
        pb["head"].rotation_euler = Euler((math.radians(-6), 0, math.radians(14)))
        # Stride legs
        pb["thigh_L"].rotation_mode = "XYZ"
        pb["thigh_L"].rotation_euler = Euler((math.radians(22), 0, 0))
        pb["shin_L"].rotation_mode = "XYZ"
        pb["shin_L"].rotation_euler = Euler((math.radians(-16), 0, 0))
        pb["thigh_R"].rotation_mode = "XYZ"
        pb["thigh_R"].rotation_euler = Euler((math.radians(-20), 0, 0))
        pb["shin_R"].rotation_mode = "XYZ"
        pb["shin_R"].rotation_euler = Euler((math.radians(-28), 0, 0))
        # Left arm clutching wrapped painting close to body; right arm swinging
        pb["upper_arm_L"].rotation_mode = "XYZ"
        pb["upper_arm_L"].rotation_euler = Euler((math.radians(18), 0, math.radians(-10)))
        pb["forearm_L"].rotation_mode = "XYZ"
        pb["forearm_L"].rotation_euler = Euler((math.radians(62), 0, math.radians(18)))
        pb["upper_arm_R"].rotation_mode = "XYZ"
        pb["upper_arm_R"].rotation_euler = Euler((math.radians(-18), 0, math.radians(8)))
        pb["forearm_R"].rotation_mode = "XYZ"
        pb["forearm_R"].rotation_euler = Euler((math.radians(24), 0, 0))
        bpy.ops.object.mode_set(mode="OBJECT")

    return arm_obj
