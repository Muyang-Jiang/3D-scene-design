"""A watercolor study of pampas grass at dusk. Blender 5.2, no external assets."""
from math import cos, sin, sqrt, exp, pi
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(1, str(ROOT.parents[1] / 'scripts'))
import plumes
import wildfield
import pastelsky
from render_coast import render

rng = Random(238)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = False
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Apricot haze")
scene.world.color = (.95,.64,.37)


def collection(label):
    layer = bpy.data.collections.new(label)
    scene.collection.children.link(layer)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[label]


def paint(name, vertices, faces, colors):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    attr = mesh.color_attributes.new(name='Watercolor', type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set('color', np.asarray(colors, dtype='f').ravel())
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    material = bpy.data.materials.new(name)
    material.diffuse_color = colors[len(colors)//2]
    tree = material.node_tree
    tree.nodes.clear()
    pigments = tree.nodes.new('ShaderNodeVertexColor')
    pigments.layer_name = 'Watercolor'
    pigments.location = (-430,0)
    pigment = tree.nodes.new('ShaderNodeEmission')
    pigment.location = (-180,0)
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(pigments.outputs[0],pigment.inputs[0])
    tree.links.new(pigment.outputs[0],output.inputs[0])
    mesh.materials.append(material)
    return obj


def ground(x,y):
    return (.065*sin(x*1.7+y*.81) + .042*cos(y*2.35-x*.93) +
            .012*sin(x*4.4+y*2.5)) * min(1,max(0,(8-y)/6))


def blend(a,b,f):
    return tuple(i+(j-i)*f for i,j in zip(a,b))


def earth():
    # A denser grid near the lens, receding into long horizontal fields.
    stops = [(3,(.32,.39,.103)), (5,(.41,.45,.137)), (7,(.254,.31,.077)),
             (9,(.196,.252,.076)), (10.4,(.344,.38,.123)), (13,(.51,.455,.16)),
             (16,(.416,.424,.146)), (17,(.27,.32,.099)), (19,(.35,.42,.21)),
             (22,(.377,.445,.25)), (23,(.268,.306,.159)), (31,(.496,.418,.219)),
             (60,(.62,.38,.24)), (110,(.65,.42,.34))]
    verts,faces,colors = [],[],[]
    nx,ny = 465,355
    for j in range(ny):
        depth = 2.05 * exp(j/(ny-1)*3.95)
        y = depth-10
        for i in range(nx):
            u = i/(nx-1)-.5
            x = 1.24*u*depth
            z = ground(x,y)
            k = len(verts)
            verts.append((x,y,z))
            if i and j:
                faces.append((k-nx-1,k-nx,k,k-1))
            if y < 4:
                c = wildfield.grass_color(x,y,z)
            else:
                band = y*(1+.046*sin(u*13)+.024*cos(u*24+y*.25))
                for (a,ca),(b,cb) in zip(stops,stops[1:]):
                    if band < b:
                        c = blend(ca, cb, (band-a)/(b-a))
                        break
                haze = exp(-((u-.04)/.098)**2)*min(.92,.09+.027*y)
                c = blend(c,(1.12,.407,.085),haze)
            shift = noise.fractal(Vector((u*27, j*.071, .4)),.82,2,4)
            colors.append((*[max(.006,q*(1+.16*shift+rng.uniform(-.043,.043))) for q in c],1))
    paint('Fields • layers of ochre and green',verts,faces,colors)


def horizon():
    for j,(y,h,tint) in enumerate([(78,.19,(.55,.352,.314)),(52,.041,(.353,.245,.234))]):
        vertices,faces,colors = [],[],[]
        for i in range(1501):
            u = i/1500-.5
            x = u*1.23*(y+10)
            forest = exp(-((u-.247)/.035)**2)
            z = h + .19*sin(13*u-.9+j)+.11*cos(24*u)+.04*sin(117*u)
            z += (.13+.43*forest)*noise.fractal(Vector((x*1.55,1,j)),.74,2,4)+.45*forest
            if j==1:
                z = max(.015,.43*z+.094)
            glow = .87*exp(-((u-.04)/.181)**2)
            color = blend(tint,(1,.349,.099),glow)
            k = len(vertices)
            vertices.extend(((x,y,-.32),(x,y,z)))
            colors.extend([(*blend(color,(.79,.46,.263),.3),1),(*color,1)])
            if i:
                faces.append((k-2,k,k+1,k-1))
        paint('Far treeline',vertices,faces,colors)


def flock():
    # Each bird has two tapered, arched wings with a different bank.
    poses = [( .638,.155,.031, .06),(.677,.19,.018,-.17),(.706,.215,.014,.13),
             (.733,.177,.021,-.18),(.763,.148,.023,-.34),(.574,.211,.012,.07),
             (.621,.221,.009,-.13),(.697,.215,.008,-.26)]
    for idx,(u,v,w,roll) in enumerate(poses):
        depth = 23+idx*2
        position = scene.camera.matrix_world @ Vector(((u-.5)*depth,(.5-v)*depth*9/16,-depth))
        verts,faces,colors = [],[],[]
        shade = (.149,.095,.082) if idx<5 else (.36,.229,.159)
        for side in [-1,1]:
            for m in range(14):
                t=m/13
                a=side*t*.5
                b=.29*sin(t*1.85)+.06*t
                span=(1-t)**.7*(.055+.03*sin(t*7))
                for sign in (-1,1):
                    z=b+span*sign
                    point=Vector((a*cos(roll)-z*sin(roll),.09*sin(t*pi)+sign*.024,
                                  a*sin(roll)+z*cos(roll)))
                    verts.append(tuple(position+point*w*depth))
                    colors.append((*blend(shade,(.59,.359,.19),.3*t),1))
                k=len(verts)
                if m:
                    faces.append((k-4,k-3,k-1,k-2))
        paint('Swallow %02d' % (idx+1),verts,faces,colors)


collection('01 • Evening sky')
bpy.ops.object.camera_add(location=(0,-10,1.6))
cam = scene.camera = bpy.context.object
cam.rotation_euler = Vector((0,1,-.13)).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 36
cam.data.clip_end = 2000
cam.data.passepartout_alpha = 1
bpy.context.view_layer.update()
pastelsky.build()
collection('02 • Rolling fields')
earth()
horizon()
collection('03 • Swallows')
flock()
collection('04 • Meadow and wildflowers')
wildfield.build(ground)
collection('05 • Silver plumes')
plumes.build(ground)

# Slight pigment bleed and rough edges on a paper-like surface.
tree = bpy.data.node_groups.new("Watercolour paper", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")

def comp(kind,x,y):
    node=tree.nodes.new(kind)
    node.location=x,y
    return node

link=tree.links.new
layers=comp("CompositorNodeRLayers",-670,300)
fiber=comp("ShaderNodeTexNoise",-890,-100)
fiber.inputs["Scale"].default_value=270
fiber.inputs["Detail"].default_value=3.5
jitter=comp("ShaderNodeVectorMath",-645,-100)
jitter.operation="MULTIPLY_ADD"
link(fiber.outputs[1],jitter.inputs[0])
jitter.inputs[1].default_value=(6.6,6,0)
jitter.inputs[2].default_value=(-3.3,-3,0)
warp=comp("CompositorNodeDisplace",-375,300)
link(layers.outputs["Image"],warp.inputs[0])
link(jitter.outputs[0],warp.inputs[1])
blur=comp("CompositorNodeBlur",-140,300)
blur.inputs["Size"].default_value=(3.2,3.2)
link(warp.outputs[0],blur.inputs[0])
finish=comp("NodeGroupOutput",150,300)
link(blur.outputs[0],finish.inputs[0])

for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_perspective = 'CAMERA'
        space.overlay.show_overlays = False
        space.shading.color_type = 'MATERIAL'
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
out = ROOT / 'outputs'
out.mkdir(exist_ok=True)
scene.render.filepath = '//silvergrass.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'silvergrass.blend'),compress=True)
render(still_only=True)


