"""Silvergrass island. Metres, Z up, north beach along +Y."""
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
import islandgrass, silverplants, islandsea

out = ROOT / 'outputs'
out.mkdir(exist_ok=True)
rng = Random(711)
rand = rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 24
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

def inland(x,y):
    # Signed coastal distance shared by terrain, plants, water and collisions.
    u,v = x/41,(y+29)/30
    a = atan2(u,v)
    r = hypot(u,v)
    delta = 1.14*sin(7*a)+.58*cos(13*a)+.31*sin(23*a)+.115*sin(47*a)
    return 30*(1-r) + delta*ease(r*2)

def path(x,y):
    return abs(x-1.4*sin(.55*y)) + max(0,-24-y)

def ground(x,y):
    d = inland(x,y)
    dunes = .22*sin(.68*x+.44*y)+.18*cos(.64*y-.25*x)+.055*sin(1.77*x+1.32*y)
    hills = 3.6*exp(-((x+14)/11)**2-((y+29)/13)**2)+2.6*exp(-((x-16)/9)**2-((y+24)/9)**2)
    return .085*min(13,d)+ease((d-1.5)/5)*(.26+dunes+hills-.15*exp(-path(x,y)**2))

def terrain(nx,ny,collision=False):
    verts,faces,colors=[],[],[]
    for j in range(ny+1):
        y = -66+74*j/ny
        for i in range(nx+1):
            x = -51+102*i/nx
            k = len(verts)
            z = ground(x,y)
            verts.append((x,y,z))
            if i and j:
                faces.append((k-nx-2,k-nx-1,k,k-1))
            if collision:
                continue
            d = inland(x,y)
            wash = noise.fractal(Vector((x*.38,y*.38,.51)),.78,2,4)
            sand = mix((.36,.211,.108),(.97,.708,.407),ease((d-.45+wash*.32)/1.38))
            turf = mix((.077,.159,.046),(.416,.468,.085),ease(.45+wash*.64+.16*sin(x*.8+y*.32)))
            cover = ease((d-3.74+wash*.57)/1.19)*ease((path(x,y)-.49+.18*wash)/.67)
            c = mix(sand,turf,cover)
            colors.extend((*[q*(1+.096*wash) for q in c],1))
    if collision:
        proxy = mesh('Island • collision proxy',verts,faces)
        proxy.hide_render = True
        proxy.display_type = 'WIRE'
        proxy.hide_set(True)
        return
    mat = paint('Dune soil • wet sand to grass',(.49,.47,.18))
    land = mesh('Island • continuous ground',verts,faces,mat)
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
main=camera('Dune • facing north',(0,-14,5),(0,1,-.21),27)
reverse=camera('Foreshore • facing inland',(5,3.8,2.25),(-.42,-1,-.07),25)
side=camera('Cove • looking west',(16,-4,5.2),(-1,.24,-.28),26)
overview=camera('Survey • island',(-51,50,76),(51,-79,-76),33)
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
sun=Vector((.09,1,.09)).normalized()
bpy.ops.object.light_add(type='SUN',location=(-6,12,8))
lamp=bpy.context.object
lamp.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
lamp.data.energy=4.5
lamp.data.angle=radians(1.15)
lamp.data.color=(1,.644,.348)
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
terrain(430,320)
group('04 • Physics guides')
terrain(104,76,True)
group('05 • Tidal water')
islandsea.build(inland)

group('06 • Outer islands')
for idx,(x,y,a,b,h) in enumerate([(-134,221,86,48,15),(160,282,102,42,19),
        (-246,-86,109,70,25),(188,-177,87,65,27),(-68,-304,95,50,16)]):
    verts,faces=[],[]
    for j in range(54):
        for i in range(93):
            u,v = (i/92-.5)*2.7,(j/53-.5)*2.7
            n = noise.fractal(Vector((u*2,v*2,idx+.55)),.87,2,5)
            z = h*(.88-u*u-v*v+.38*n+.13*sin(8*u+v))
            k = len(verts)
            verts.append((x+a*u,y+b*v,z))
            if i and j:
                faces.append((k-94,k-93,k,k-1))
    mat = paint('Heather limestone',(.125,.154,.141))
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Emission Color'].default_value = (.51,.333,.316,1)
    bsdf.inputs['Emission Strength'].default_value = .76
    mesh('Outer headland',verts,faces,mat)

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

group('07 • Rocky coves')
for idx,tint in enumerate([(.33,.216,.14),(.18,.147,.122),(.51,.41,.294)]):
    verts,faces=[],[]
    for angle in [.315,-.31,.92,1.87,2.53,3.87,4.9,5.62]:
        for j in range(19):
            a=angle+rand(-.095,.095)
            r=rand(.95,1.12)
            x,y=41*r*sin(a),30*r*cos(a)-29
            size=rand(.21,1.65)*exp(-((a-angle)*13)**2)
            lump(verts,faces,x,y,max(-.07,ground(x,y)),size,size*.81,size*rand(.45,.88))
    for j in range(950):
        a=rand(0,2*pi)
        r=rand(.83,.995)
        x,y=41*r*sin(a),30*r*cos(a)-29
        size=rand(.013,.075)
        lump(verts,faces,x,y,ground(x,y),size,size*.74,size*.47,5)
    mesh('Shingle and reefs',verts,faces,paint('Sun-worn stone',tint))

group('08 • Maritime pine groves')
def branch(v,f,p,q,r):
    k=len(v)
    axis=(q-p).normalized()
    e=axis.orthogonal().normalized()
    g=axis.cross(e)
    for j,c in enumerate([p,q]):
        for i in range(7):
            a=i*2*pi/7
            v.append(tuple(c+(e*cos(a)+g*sin(a))*r*(1-.48*j)))
            if j:
                u=k+i
                w=k+(i+1)%7
                f.append((u,w,w+7,u+7))

trunk,branches=[],[]
crowns=[([],[]) for _ in range(3)]
for cx,cy in [(-15,-17),(-22,-26),(14,-18),(24,-30),(4,-44),(-13,-41),(-29,-31)]:
    for _ in range(6):
        x,y=cx+rand(-5,5),cy+rand(-5,5)
        if inland(x,y)<6: continue
        p=Vector((x,y,ground(x,y)-.35))
        h=rand(2.4,5.1)
        q=p+Vector((rand(-.28,.28),rand(-.3,.3),h*.73))
        branch(trunk,branches,p,q,h*.045)
        for j in range(7):
            a=j*2.4
            offset = rand(.12,.42)*h
            end=q+Vector((offset*sin(a),offset*cos(a),rand(.23,.38)*h-.2*offset))
            branch(trunk,branches,q.lerp(p,rand(0,.23)),end,.021*h)
            lump(*rng.choice(crowns),*end,.32*h,.3*h,.155*h)
mesh('Pine trunks',trunk,branches,paint('Bark',(.175,.078,.04)))
for (v,f),c in zip(crowns,[(.088,.164,.051),(.17,.228,.075),(.056,.118,.041)]):
    mesh('Pine canopy',v,f,paint('Needles',c))

group('09 • Gulls')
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
    bird.rotation_euler=(0,bank,rand(-.45,.45))

group('10 • Grass and wildflowers')
islandgrass.build(ground,inland)
group('11 • Silvergrass')
silverplants.build(ground,inland)

# Every shared plant mesh carries one flexible tip shape and root weights.
# Different variants bend at different phases without duplicating instance data.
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
s.render.filepath='//island.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'island.blend'),compress=True)
render(still_only=True)
s.render.resolution_percentage=60
s.cycles.samples=10
for cam,filename in [(side,'shore'),(reverse,'inland'),(overview,'overview')]:
    s.camera=cam
    s.render.filepath=f'//island_{filename}.png'
    bpy.ops.render.render(write_still=True)
