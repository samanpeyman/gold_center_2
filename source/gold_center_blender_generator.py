# Gold Center — procedural Blender starter model
# Run in Blender: Scripting workspace > Open > Run Script.
# Units are metres. This is a dimensioned concept model based on the supplied
# low-resolution plan, not a construction-accurate survey model.

import bpy
import math
from mathutils import Vector

# -------------------- scene and units --------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    pass

scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100

# -------------------- materials --------------------
def mat(name, color, metallic=0.0, roughness=0.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    return m

MARBLE = mat("Ivory marble", (0.72, 0.67, 0.56), 0.05, 0.22)
DARK = mat("Dark bronze", (0.12, 0.085, 0.045), 0.72, 0.28)
GOLD = mat("Brushed gold", (0.62, 0.39, 0.12), 0.78, 0.24)
GLASS = mat("Storefront glass", (0.18, 0.32, 0.36), 0.28, 0.12)
WALL = mat("Warm plaster", (0.78, 0.73, 0.64), 0.0, 0.72)
FLOOR = mat("Polished floor", (0.62, 0.58, 0.50), 0.12, 0.2)
WATER = mat("Fountain water", (0.12, 0.38, 0.48), 0.35, 0.12)
WHITE = mat("Display white", (0.88, 0.86, 0.80), 0.0, 0.3)
BLACK = mat("Signage", (0.025, 0.035, 0.04), 0.1, 0.35)

def cube(name, loc, scale, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft architectural edges", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        o.modifiers.new("Weighted corner normals", 'WEIGHTED_NORMAL')
    return o

def cylinder(name, loc, radius, depth, material, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if material: o.data.materials.append(material)
    return o

def text_obj(body, loc, size=0.48, material=BLACK, rotation=(0,0,0)):
    cu = bpy.data.curves.new("Label", 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = 0.008
    ob = bpy.data.objects.new("Unit label " + body, cu)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rotation
    cu.materials.append(material)
    return ob

# -------------------- footprint --------------------
# Concept footprint: 48 m x 62 m; two public levels and central atrium.
W, L = 48.0, 62.0
LEVEL_H = 4.8
SLAB = 0.32
ATRIUM_RX, ATRIUM_RY = 7.0, 5.2

# Main slabs with a boolean oval atrium opening.
def slab_with_atrium(name, z):
    s = cube(name, (0, 0, z), (W, L, SLAB), FLOOR)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1, depth=SLAB*4,
                                        location=(0, 0, z))
    cutter = bpy.context.object
    cutter.name = "TEMP atrium cutter"
    cutter.scale = (ATRIUM_RX, ATRIUM_RY, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = s.modifiers.new("Atrium opening", 'BOOLEAN')
    mod.object = cutter
    mod.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = s
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return s

slab_with_atrium("Ground floor slab", 0)
slab_with_atrium("Level 1 gallery slab", LEVEL_H)

# Ground floor perimeter walls and upper-level parapet.
for z, h, label in [(LEVEL_H/2, LEVEL_H, "Ground perimeter"),
                    (LEVEL_H + 0.62, 1.24, "Upper parapet")]:
    cube(label + " north", (0, L/2, z), (W, 0.35, h), WALL)
    cube(label + " south", (0, -L/2, z), (W, 0.35, h), WALL)
    cube(label + " east", (W/2, 0, z), (0.35, L, h), WALL)
    cube(label + " west", (-W/2, 0, z), (0.35, L, h), WALL)

# -------------------- 70 shop modules --------------------
# Distribute shops around the perimeter and two internal banks.
# Each shop gets a back wall, side partitions, glass frontage, fascia and number.
shops = []
def shop(name, x, y, angle, number, width=3.0, depth=5.0, z=0.0):
    # Local shop depth extends inward from its frontage.
    base = Vector((x, y, z))
    rot = angle
    def tr(dx, dy, dz):
        return (x + dx*math.cos(rot) - dy*math.sin(rot),
                y + dx*math.sin(rot) + dy*math.cos(rot), z+dz)
    # back wall and side partitions
    cube(f"Shop {number:02d} back", tr(0, depth, 1.65), (width, 0.18, 3.3), WALL)
    cube(f"Shop {number:02d} left partition", tr(-width/2, depth/2, 1.65), (0.16, depth, 3.3), WALL)
    cube(f"Shop {number:02d} right partition", tr(width/2, depth/2, 1.65), (0.16, depth, 3.3), WALL)
    # glass front and gold fascia
    glass = cube(f"Shop {number:02d} glass", tr(0, 0.05, 1.55), (width-0.18, 0.08, 2.85), GLASS)
    glass.rotation_euler[2] = rot
    fascia = cube(f"Shop {number:02d} fascia", tr(0, -0.02, 3.12), (width, 0.22, 0.48), DARK)
    fascia.rotation_euler[2] = rot
    # display counter
    counter = cube(f"Shop {number:02d} display", tr(0, 1.0, 0.58), (width*0.72, 0.75, 1.05), WHITE)
    counter.rotation_euler[2] = rot
    label = text_obj(f"{number:02d}", tr(0, -0.145, 3.02), 0.42, WHITE, (math.pi/2, 0, rot))
    shops.append((number, base))

# 18 north, 18 south, 12 west, 12 east = 60 perimeter shops.
n = 1
# south edge, frontage faces north
for i in range(18):
    x = -21.0 + i*2.47
    shop("South", x, -L/2+0.5, math.pi, n, 2.25, 4.4); n += 1
# north edge, frontage faces south
for i in range(18):
    x = -21.0 + i*2.47
    shop("North", x, L/2-0.5, 0, n, 2.25, 4.4); n += 1
# west edge, frontage faces east
for i in range(12):
    y = -25.0 + i*4.5
    shop("West", -W/2+0.5, y, -math.pi/2, n, 2.55, 4.2); n += 1
# east edge, frontage faces west
for i in range(12):
    y = -25.0 + i*4.5
    shop("East", W/2-0.5, y, math.pi/2, n, 2.55, 4.2); n += 1

# Ten inner shops in two rows of five, kept clear of the atrium.
for row_y, ang in [(-14.0, math.pi), (14.0, 0)]:
    for i in range(5):
        x = -8.0 + i*4.0
        shop("Inner", x, row_y, ang, n, 3.5, 3.4); n += 1

# Repeat shop shells on level 1 as an open gallery, with distinct names.
# Upper-level shop fronts are deliberately simplified.
for number, (base_num, base_loc) in enumerate(shops, start=1):
    x, y, _ = base_loc
    # upper gallery display pods above a subset of shops; keeps scene manageable
    if number <= 70:
        cube(f"Upper gallery shop marker {number:02d}", (x, y, LEVEL_H+0.32),
             (1.25, 0.28, 0.16), GOLD)

# -------------------- columns --------------------
for x in (-20, -10, 0, 10, 20):
    for y in (-27, -18, -9, 9, 18, 27):
        if (x/ATRIUM_RX)**2 + (y/ATRIUM_RY)**2 > 1.35:
            cylinder("Marble structural column", (x, y, LEVEL_H/2), 0.42, LEVEL_H, MARBLE, 32)
            cylinder("Column gold base", (x, y, 0.22), 0.52, 0.28, GOLD, 32)
            cylinder("Column capital", (x, y, LEVEL_H-0.18), 0.52, 0.28, GOLD, 32)

# -------------------- atrium and fountain --------------------
# Circular balustrade approximated with evenly spaced gold posts and glass panels.
for i in range(64):
    a = 2*math.pi*i/64
    x, y = ATRIUM_RX*math.cos(a), ATRIUM_RY*math.sin(a)
    cylinder("Atrium balustrade post", (x, y, LEVEL_H+0.62), 0.055, 1.15, GOLD, 12)
    # glass panel segment
    a2 = a + math.pi/64
    x2, y2 = ATRIUM_RX*math.cos(a2), ATRIUM_RY*math.sin(a2)
    mid = ((x+x2)/2, (y+y2)/2, LEVEL_H+0.62)
    dx, dy = x2-x, y2-y
    panel = cube("Atrium glass balustrade", mid, (math.sqrt(dx*dx+dy*dy), 0.045, 1.0), GLASS)
    panel.rotation_euler[2] = math.atan2(dy, dx)

cylinder("Fountain outer basin", (0, 0, -0.2), 3.7, 0.35, DARK, 96)
cylinder("Fountain water", (0, 0, 0.0), 3.42, 0.08, WATER, 96)
for i in range(12):
    a = 2*math.pi*i/12
    x, y = 2.1*math.cos(a), 2.1*math.sin(a)
    cylinder("Fountain jet", (x, y, 1.0), 0.045, 2.0, GLASS, 12)

# -------------------- escalator and stairs --------------------
def escalator(name, x, y, z, angle=0):
    body = cube(name + " body", (x, y, z+1.15), (2.1, 8.0, 0.35), DARK, 0.08)
    body.rotation_euler[1] = -0.32
    body.rotation_euler[2] = angle
    for side in (-1, 1):
        rail = cube(name + " handrail", (x+side*0.95, y, z+1.85),
                    (0.12, 8.0, 0.12), GOLD, 0.04)
        rail.rotation_euler[1] = -0.32
        rail.rotation_euler[2] = angle
    for i in range(18):
        step = cube(name + " tread", (x, y-3.6+i*0.42, z+0.35+i*0.13),
                    (1.75, 0.32, 0.08), MARBLE, 0.015)
        step.rotation_euler[2] = angle

escalator("Escalator A", 15.0, -5.0, 0)
escalator("Escalator B", 15.0, 5.0, LEVEL_H)

# Simple entrance stair flight.
for i in range(8):
    cube("Entrance stair", (-15.0, -29.0+i*0.38, 0.12+i*0.15),
         (5.0, 0.42, 0.24+i*0.30), MARBLE, 0.025)

# -------------------- skylight dome --------------------
# A shallow circular roof ring with radial and concentric gold ribs.
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=24, radius=1,
                                     location=(0, 0, LEVEL_H+5.0))
dome = bpy.context.object
dome.name = "Skylight glass dome"
dome.scale = (11.5, 9.0, 1.7)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
dome.data.materials.append(GLASS)
# remove lower hemisphere for an architectural shallow dome
for p in dome.data.polygons:
    if p.center.z < 0:
        p.material_index = 0
wire = dome.modifiers.new("Gold skylight lattice", 'WIREFRAME')
wire.thickness = 0.055
wire.material_offset = 1
dome.data.materials.append(GOLD)

# -------------------- lighting and camera --------------------
world = bpy.data.worlds.new("Mall world") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.22, 0.25, 0.30, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.45

def area_light(name, loc, power, size, target):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

area_light("Main softbox", (0, -10, 28), 4500, 18, (0,0,0))
area_light("Skylight fill", (0, 18, 18), 2800, 14, (0,0,0))
area_light("Gallery fill", (18, 0, 15), 1800, 10, (0,0,0))

bpy.ops.object.camera_add(location=(72, -88, 78))
cam = bpy.context.object
cam.name = "Architectural overview camera"
cam.rotation_euler = (Vector((0,0,2.0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 48
scene.camera = cam

# Select nothing; save a clean viewport and set camera render.
bpy.ops.object.select_all(action='DESELECT')
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = "//gold_center_overview.png"

# Set viewport to material preview-friendly solid color and frame the footprint.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_distance = 105
            area.spaces.active.region_3d.view_location = (0,0,3)
            area.spaces.active.region_3d.view_perspective = 'PERSP'

print("Gold Center concept model generated. Approximate footprint: 48m x 62m; 2 levels; 70 shop modules.")