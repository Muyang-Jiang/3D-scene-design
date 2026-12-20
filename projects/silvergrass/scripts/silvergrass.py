"""Silvergrass beach. Metres, Z up, north beach along +Y."""
from math import sin, cos, exp, hypot, pi, radians, atan2
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(1, str(ROOT.parents[1] / 'scripts'))
from render_coast import render
import dune_plants, surf

out = ROOT / 'outputs'
out.mkdir(exist_ok=True)
rng = Random(711)
rand = rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 36
s.cycles.max_bounces = 4
s.cycles.sample_clamp_indirect = 3
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 1920,1080
s.render.resolution_percentage = 100
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.unit_settings.system = 'METRIC'
s.frame_end = 192
s.render.fps = 24

def group(label):
    col = bpy.data.collections.new(label)
    s.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[label]
    return col

def mesh(name, verts, faces, mat=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if mat:
        data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True]*len(faces))
    ob = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    return ob

def paint(label, rgb):
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*rgb,1)
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs[0].default_value = mat.diffuse_color
    bsdf.inputs['Roughness'].default_value = .83
    return mat

def ease(x):
    x = min(1,max(0,x))
    return x*x*(3-2*x)

def mix(a,b,f):
    return tuple(v+(w-v)*f for v,w in zip(a,b))

def shore(x):
    return .69*sin(.245*x)+.29*cos(.53*x)+.125*sin(1.09*x)+.039*x

def inland(x,y):
    return shore(x)-y

def margin(x,y):
    # An irregular dune toe, with one narrow footpath to the tidal flat.
    toe=inland(x,y)-9.1+.59*sin(.87*x)+.48*cos(.36*x)
    return min(toe,abs(x-1.32*sin(y*.62))-.7)

def ground(x,y):
    d=inland(x,y)
    dune=.49+.23*cos(x*.81+y*.46)+.148*sin(y*1.35-.3*x)+.07*sin(x*2.2+y*.6)
    ridge=(2.3+.78*sin(.36*x)+.52*cos(.7*x))*ease((d-16)/10)
    return .065*min(20,d)+ease((d-4)/6)*dune+ridge-.14*ease(margin(x,y)+2)*exp(-margin(x,y)**2)
def terrain(nx,ny,collision=False):
    verts,faces,colors=[],[],[]
    for j in range(ny+1):
        y = -29+44*j/ny
        for i in range(nx+1):
            x = -52+104*i/nx
            k = len(verts)
            z = ground(x,y)
            verts.append((x,y,z))
            if i and j:
                faces.append((k-nx-2,k-nx-1,k,k-1))
            if collision:
                continue
            d = inland(x,y)
            wash = noise.fractal(Vector((x*.38,y*.38,.51)),.78,2,4)
            sand = mix((.466,.342,.193),(.959,.834,.565),ease((d-1.64+wash*.4)/1.36))
            turf = mix((.077,.159,.046),(.416,.468,.085),ease(.45+wash*.64+.16*sin(x*.8+y*.32)))
            cover = ease((margin(x,y)+.42+wash*.31)/.94)
            c = mix(sand,turf,cover)
            colors.extend((*[q*(1+.096*wash) for q in c],1))
    if collision:
        proxy = mesh('Beach • collision proxy',verts,faces)
        proxy.hide_render = True
        proxy.display_type = 'WIRE'
        proxy.hide_set(True)
        return
    mat = paint('Dune soil • wet sand to grass',(.49,.47,.18))
    land = mesh('Beach • continuous ground',verts,faces,mat)
    attr = land.data.color_attributes.new(name='Albedo',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',colors)
    t = mat.node_tree
    bsdf = t.nodes.get('Principled BSDF')
    attr = t.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Albedo'
    attr.location = (-520,360)
    t.links.new(attr.outputs[0],bsdf.inputs[0])
    pos = t.nodes.new('ShaderNodeNewGeometry')
    pos.location = (-930,-180)
    tex = t.nodes.new('ShaderNodeTexNoise')
    tex.location = (-700,-180)
    tex.inputs['Scale'].default_value = 73
    t.links.new(pos.outputs[0],tex.inputs[0])
    bump = t.nodes.new('ShaderNodeBump')
    bump.location = (-390,-180)
    bump.inputs['Strength'].default_value = .39
    bump.inputs['Distance'].default_value = .016
    t.links.new(tex.outputs[0],bump.inputs['Height'])
    t.links.new(bump.outputs[0],bsdf.inputs['Normal'])

def camera(name,xyz,look,lens):
    bpy.ops.object.camera_add(location=xyz)
    obj=bpy.context.object
    obj.name=name
    obj.rotation_euler=Vector(look).to_track_quat('-Z','Y').to_euler()
    obj.data.lens=lens
    obj.data.clip_end=5000
    obj.data.passepartout_alpha=1
    return obj

group('01 • Viewpoints')
# The two high cameras share the same beach. The closer crop follows the
# reference waterline; the wider one includes the meadow at the foot of frame.
main=camera('01 • Silvergrass shore',(0,-27,75),(0,28.25,-75),29)
reference=camera('02 • Surf study',(0,-21,32),(0,21,-32),39)
dune=camera('03 • Above the flowers',(0,-18,5.65),(0,1,-.178),26)
side=camera('04 • Walk along the water',(17,-8,3.55),(-1,.25,-.19),31)
reverse=camera('05 • Looking inland',(1,2,2.5),(-.25,-1,-.022),29)
s.camera=main
def graph(tree):
    def node(typ,*args,**kw):
        n=tree.nodes.new('ShaderNode'+typ)
        for k,val in kw.items():
            setattr(n,k,val)
        for i,val in enumerate(args):
            if isinstance(val,bpy.types.NodeSocket):
                tree.links.new(val,n.inputs[i])
            elif val is not None:
                n.inputs[i].default_value=val
        n.location=(-1600+220*(len(tree.nodes)%8), -380*(len(tree.nodes)//8))
        return n
    def ramp(x, stops):
        n=node('ValToRGB',x)
        r=n.color_ramp
        for i,(p,c) in enumerate(stops):
            el=r.elements[i] if i<2 else r.elements.new(p)
            el.position=p
            el.color=(*c,1)
        return n.outputs[0]
    return node,ramp


group('02 • Sunset')
sun=Vector((-.18,1,.105)).normalized()
bpy.ops.object.light_add(type='SUN',location=(-6,12,8))
lamp=bpy.context.object
lamp.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
lamp.data.energy=4.1
lamp.data.angle=radians(1.15)
lamp.data.color=(1,.811,.534)
s.world=w=bpy.data.worlds.new('Apricot and pearl')

t=w.node_tree
t.nodes.clear()
node,ramp=graph(t)
direction=node('VectorMath',node('NewGeometry').outputs['Incoming'],(-1,-1,-1),operation='MULTIPLY').outputs[0]
z=node('SeparateXYZ',direction).outputs[2]
dist=node('VectorMath',direction,sun,operation='DISTANCE').outputs[1]
sky=ramp(z,[(0,(1.92,.845,.42)),(.058,(1.64,.733,.412)),(.155,(.50,.55,.67)),(.32,(.18,.38,.66)),(1,(.14,.28,.63))])
stretch=node('VectorMath',direction,(2,2,15),operation='MULTIPLY').outputs[0]
cloud=node('TexNoise',stretch,None,3.7,7,.58).outputs[0]
veil=ramp(cloud,[(.46,(0,0,0)),(.59,(.34,.34,.34)),(.69,(.79,.79,.79))])
sky=node('MixRGB',veil,sky,(1.82,.95,.58,1)).outputs[0]
halo=ramp(dist,[(0,(18,9,3)),(.024,(6,2.7,.71)),(.085,(1.5,.61,.14)),(.22,(.56,.183,.018)),(.55,(0,0,0))])
sky=node('MixRGB',1,sky,halo,blend_type='ADD').outputs[0]
disk=node('Math',dist,.024,operation='LESS_THAN').outputs[0]
visible=node('MixRGB',disk,sky,(45,30,13,1)).outputs[0]
light=node('MixRGB',node('LightPath').outputs[0],sky,visible).outputs[0]
node('OutputWorld',node('Background',light,.97).outputs[0])


group('03 • Terrain')
terrain(520,260)
group('04 • Physics guides')
terrain(130,65,True)
group('05 • Tidal water')
surf.build(shore)

def lump(v,f,x,y,z,rx,ry,rz,count=8):
    k=len(v)
    for j,(h,w) in enumerate([(-.96,.49),(-.21,1),(.54,.83),(.95,.4)]):
        for i in range(count):
            a=i*2*pi/count+.15*j
            r=w*rand(.78,1.18)
            v.append((x+rx*r*cos(a),y+ry*r*sin(a),z+rz*(h+rand(-.08,.08))))
            if j:
                p=k+(j-1)*count+i
                q=k+(j-1)*count+(i+1)%count
                f.append((p,q,q+count,p+count))
    f.extend([tuple(range(k+count*3,k+count*4)),tuple(reversed(range(k,k+count)))])

group('06 • Beach stones and shells')
for i,color in enumerate([(.84,.66,.47),(.31,.218,.136),(.98,.887,.68)]):
    v,f=[],[]
    for j in range(680):
        x=rand(-49,49)
        d=rand(2.3,9.3) if j%3==0 else 3.15+.41*sin(.97*x)+rand(-.31,.31)
        y=shore(x)-d
        r=rand(.009,.057)
        lump(v,f,x,y,ground(x,y),r,r*.74,r*.34,5)
    mesh('Tide line',v,f,paint('Shell fragments',color))
# Extend the beach profile beyond the playable strip for grazing views.
for sign in (-1,1):
    v,f=[],[]
    for step in range(31):
        for row in range(81):
            y=-29+44*row/80
            x=52*sign
            z=ground(x,y)+ease(step/6)*(.025*step+.5*sin(step*.51))*ease((shore(x)-y-2)/10)
            k=len(v)
            v.append((x+sign*step**1.7,y,z))
            if step and row:
                face=(k-82,k-1,k,k-81)
                f.append(face if sign>0 else face[::-1])
    mesh('Distant sand',v,f,paint('Distant sand',(.90,.775,.51)))
group('07 • Gulls')
gull=paint('Pearl feathers',(.86,.805,.677))
for x,y,z,bank in [(9,19,8.6,.13),(12,24,8.1,-.21),(17,28,9.2,.31),
                   (7,28,7.6,-.22),(20,32,10.8,.1),(11,33,8.8,.38)]:
    v,f=[],[]
    lump(v,f,0,0,0,.066,.32,.078)
    lump(v,f,0,-.27,.058,.063,.12,.066)
    for side_sign in [-1,1]:
        start=len(v)
        for j in range(12):
            t=j/11
            for dy,dz in [(-1,0),(0,1),(1,0),(0,-1)]:
                v.append((side_sign*t*.82,t*t*.26+dy*.145*(1-t*.97),
                          .26*sin(t*2.6)+dz*.043*(1-.92*t)))
                if j:
                    u=len(v)-1
                    q=start+j*4+(u-start+1)%4
                    f.append((u-4,q-4,q,u))
    bird=mesh('Gull',v,f,gull)
    bird.location=x,y,z
    bird.rotation_euler=(0,bank,-.98)
    # Gliding south-west, with a shallow bank in the sea breeze.
    for frame in range(1,194,4):
        seconds=(frame-1)/24
        bird.location=(x-2.9*seconds,y-1.72*seconds,z+.26*(sin(1.4*seconds+x)-sin(x)))
        bird.rotation_euler.y=bank+.1*sin(1.4*seconds+x)
        bird.keyframe_insert(data_path='location',frame=frame)
        bird.keyframe_insert(data_path='rotation_euler',frame=frame)

group('08 • Flower dunes')
dune_plants.build(ground,shore,margin)
def breeze():
    import numpy as np
    seen=set()
    for obj in s.objects:
        if obj.type!='MESH' or obj.data in seen:
            continue
        data=obj.data
        tall=data.name.startswith('Miscanthus')
        if not tall and not data.name.startswith('Coastal tuft'):
            continue
        phase=len(seen)*2.39996
        seen.add(data)
        xyz=np.empty(3*len(data.vertices),dtype='f')
        data.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)
        weight=np.maximum(xyz[:,2],0)**2 / xyz[:,2].max()**2
        attr=data.attributes.new('WindWeight','FLOAT','POINT')
        attr.data.foreach_set('value',weight)
        obj.shape_key_add(name='Basis')
        key=obj.shape_key_add(name='Sea breeze')
        xyz[:,0]+=weight*(.175 if tall else .042)
        xyz[:,1]+=weight*.021
        key.data.foreach_set('co',xyz.ravel())
        key.slider_min=-1
        driver=key.driver_add('value').driver
        driver.expression=f".68*sin((frame-1)*{pi/48}+{phase})+.28*sin((frame-1)*{pi/19.2})"

breeze()
s.frame_set(1)

# Confine lens bloom to strong glints, leaving the white water and sand crisp.
comp = bpy.data.node_groups.new("Evening • soft glints", "CompositorNodeTree")
s.compositing_node_group = comp
comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layers = comp.nodes.new("CompositorNodeRLayers")
layers.location = (-360,0)
glow = comp.nodes.new("CompositorNodeGlare")
glow.inputs['Type'].default_value = 'Fog Glow'
glow.inputs['Threshold'].default_value = 1.85
glow.inputs['Size'].default_value = .23
glow.inputs['Strength'].default_value = .24
glow.inputs['Clamp'].default_value = True
glow.inputs['Maximum'].default_value = 14
result = comp.nodes.new('NodeGroupOutput')
result.location = (280,0)
comp.links.new(layers.outputs['Image'],glow.inputs['Image'])
comp.links.new(glow.outputs['Image'],result.inputs[0])

for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.clip_end=5000
        space.region_3d.view_distance=22
        space.region_3d.view_location=(0,-10,1)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
s.render.filepath='//silvergrass_beach.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'silvergrass_beach.blend'),compress=True)
# At 75 m the entire flock has cleared the frame edge by this point.
s.frame_set(115)
render(still_only=True)
s.frame_set(1)
s.render.resolution_percentage=75
s.cycles.samples=18
for cam,filename in [(reference,'surf'),(dune,'dune'),(side,'walk'),(reverse,'inland')]:
    s.camera=cam
    s.render.filepath=f'//silvergrass_{filename}.png'
    bpy.ops.render.render(write_still=True)
