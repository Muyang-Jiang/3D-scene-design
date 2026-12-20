"""Golden hour on a Mediterranean dune. Run with run_blender.ps1."""
import bpy

import sys
import os
import random
from math import sin, cos, exp, pi, radians
from pathlib import Path
from mathutils import Vector, noise

root = Path(__file__).resolve().parents[1]
wide = os.environ.get('COAST_VIEW', 'aerial') == 'aerial'
name = 'coast_aerial' if wide else 'coast'
sys.path.insert(0, str(root / 'scripts'))
sys.path.insert(1, str(root.parents[1] / 'scripts'))
out = root / 'outputs'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.frame_end = 192
s.render.fps = 24
s.render.resolution_x, s.render.resolution_y = 1920, 1080
s.render.resolution_percentage = 100
s.cycles.max_bounces = 5
s.cycles.samples = 48
s.cycles.use_denoising = True
s.cycles.sample_clamp_indirect = 4
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
random.seed(431)
rand = random.uniform

def group(name):
    col = bpy.data.collections.new(name)
    s.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]
    return col

def mesh(name, verts, faces, mat, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    if smooth:
        data.polygons.foreach_set('use_smooth', [True]*len(faces))
    return ob

def grid(name, nx, ny, fn, mat):
    v = [fn(i/nx, j/ny) for j in range(ny+1) for i in range(nx+1)]
    f = [(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for k in range(j*(nx+1),j*(nx+1)+nx)]
    return mesh(name,v,f,mat,True)

def mat(name,c,haze=0):
    m=bpy.data.materials.new(name)

    m.diffuse_color=(*c,1)
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*c,1)
    b.inputs['Roughness'].default_value=.81
    b.inputs['Emission Color'].default_value=(.54,.39,.38,1)
    b.inputs['Emission Strength'].default_value=haze
    return m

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

group('01   •   Camera and late sun')
bpy.ops.object.camera_add(location=(0,-10,2.35))
cam=s.camera=bpy.context.object
cam.rotation_euler=Vector((0,1,-.105)).to_track_quat('-Z','Y').to_euler()
cam.data.lens=32
if wide:
    cam.location = (0, -14, 8)
    cam.rotation_euler = Vector((0, 1, -.415)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 18.5
    cam.data.shift_y = .035
cam.data.clip_end=4000
cam.data.passepartout_alpha=1
sun=Vector((-.288,1,.103)).normalized()
if wide:
    sun = Vector((-.44, 1, .078)).normalized()
bpy.ops.object.light_add(type='SUN',location=(-6,12,8))
lamp=bpy.context.object
lamp.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
lamp.data.energy=5.3
lamp.data.angle=radians(1.15)
lamp.data.color=(1,.549,.238)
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
disk=node('Math',dist,.016,operation='LESS_THAN').outputs[0]
visible=node('MixRGB',disk,sky,(45,30,13,1)).outputs[0]
light=node('MixRGB',node('LightPath').outputs[0],sky,visible).outputs[0]
node('OutputWorld',node('Background',light,.79).outputs[0])

group('02   •   Sand and strandline')
def shore(x):
    if wide:
        return (3.8 * (1 - exp(-(x / 12)**2)) - .74 * sin(x * .32)
                + .23 * sin(x * .81) + .046 * sin(x * 2.5))
    return .38*sin(x*.57)-.33*cos(x*.77)+.065*sin(x*2.3)
def ground(x,y):
    d=shore(x)-y
    if wide:
        dunes = .24*sin(.91*x+.48*y) + .16*cos(.28*x-1.27*y) + .57
        return .095*d + min(1, max(0, (d-2.4)/3.7))**2*dunes + .033*sin(2*x+y)*min(1,max(0,d*.6))
    return .095*d+min(1,max(0,d*.44))*(.04*sin(x*2+y)+.018*cos(y*4+x)+.18*exp(-((y+5.8)/1.7)**2)*min(1,x*x*.4))

sand=mat('Shell sand • wet to dry',(.76,.51,.29))
t=sand.node_tree
node,ramp=graph(t)
p=node('NewGeometry').outputs[0]
h=node('SeparateXYZ',p).outputs[2]
wet=ramp(h,[(.018,(.23,.12,.056)),(.099,(.47,.28,.14)),(.16,(.84,.616,.392))])
grain=node('TexNoise',p,None,180,3).outputs[0]
patch=node('TexNoise',p,None,3.4,6).outputs[0]
tone=ramp(patch,[(.2,(.45,.35,.28)),(.81,(1,.96,.91))])
c=node('MixRGB',.78,wet,tone,blend_type='MULTIPLY').outputs[0]
c=node('MixRGB',.58,c,grain,blend_type='MULTIPLY').outputs[0]
b=t.nodes.get('Principled BSDF')
t.links.new(c,b.inputs[0])
t.links.new(node('Bump',.48,.009,None,grain).outputs[0],b.inputs['Normal'])
t.links.new(node('MapRange',h,0,.138,.14,.86).outputs[0],b.inputs['Roughness'])
def beach(u,v):
    x = (u-.5)*(64 if wide else 38)
    y = v*26-12
    return x,y,ground(x,y)

grid('A gently sloping beach',640 if wide else 440,240,beach,sand)

def scatter(name, material, items, box=False):
    verts,faces=[],[]
    for x,y,z,a,b,c,ang in items:
        k=len(verts)
        count=4 if box else 7
        for j in range(2 if box else 4):
            h=(-1,1)[j] if box else (-.85,-.21,.44,.92)[j]
            radius=1.414 if box else (.55,1,.86,.42)[j]
            for i in range(count):
                r=radius if box else radius*rand(.75,1.22)
                q=(i+.5)*2*pi/count
                dx,dy=a*r*cos(q),b*r*sin(q)
                verts.append((x+dx*cos(ang)-dy*sin(ang),y+dx*sin(ang)+dy*cos(ang),z+h*c))
                if j:
                    u=k+(j-1)*count+i
                    v=k+(j-1)*count+(i+1)%count
                    faces.append((u,v,v+count,u+count))
        faces.append(tuple(range(len(verts)-count,len(verts))))
        faces.append(tuple(reversed(range(k,k+count))))
    return mesh(name,verts,faces,material,not box)

for i,color in enumerate([(.18,.102,.052),(.43,.29,.19),(.89,.75,.56),(.12,.109,.099)]):
    items=[]
    for _ in range(1050 if wide else 410):
        x=rand(-21,21) if wide else rand(-5,5)
        y=rand(-6,0) if random.random()<.68 else shore(x)-rand(1.1,1.72)
        a=.004+.048*random.random()**5
        items.append((x,y,ground(x,y),a,a*rand(.4,.94),a*rand(.25,.66),rand(0,pi)))
    scatter('Sea glass and pebbles',mat('Pebble',color),items)

if wide:
    # Weathered outcrops mark the two tips of the bay.
    stone = mat('Limestone • salt weathering',(.23,.18,.14))
    tree = stone.node_tree
    node, ramp = graph(tree)
    pos = node('NewGeometry').outputs['Position']
    grain = node('TexNoise',pos,None,4.6,7,.64).outputs[0]
    veins = ramp(grain,[(.28,(.054,.045,.04)),(.52,(.24,.17,.118)),(.72,(.54,.413,.29))])
    surface = tree.nodes.get('Principled BSDF')
    tree.links.new(veins,surface.inputs['Base Color'])
    bump = node('Bump',.7,.083)
    tree.links.new(grain,bump.inputs['Height'])
    tree.links.new(bump.outputs[0],surface.inputs['Normal'])
    for x0,y0,size in [(-16,4,2.3),(-12.7,3.8,.88),(15,6,1.55),(18,8,1.9),(11,2.8,.7)]:
        rocks=[]
        for j in range(50):
            x,y=rand(-2,2),rand(-1.3,1.3)
            r=size*rand(.28,1.1)*exp(-.56*(x*x+y*y))
            rocks.append((x0+size*x,y0+size*y,.025,r,.74*r,rand(.34,.76)*r,rand(-.6,.6)))
        scatter('Limestone reef',stone,rocks)

group('03   •   The islands')
for i,(cx,cy,rx,ry,high,mist) in enumerate([
    (-385,730,265,110,37,1.42),(210,800,300,128,58,1.32),
    (-178,306,64,47,23,.76),(141,314,110,60,35,.69),
    (74,136,50,44,14,.14)]):
    if wide and i == 2:
        cx, rx, high = -260, 127, 34
    if wide and i == 4:
        cx, rx, high = 118, 85, 19
    def terrain(x,y):
        nx,ny=(x-cx)/rx,(y-cy)/ry
        n=noise.fractal(Vector((nx*2,ny*2,i+.74)),.88,2,6)
        return high*(.97-nx*nx-ny*ny+.37*n+.11*sin(9*nx+1.6*ny))
    def island(u,v):
        x,y=cx+rx*2.6*(u-.5),cy+ry*2.6*(v-.5)
        return (x,y,terrain(x,y))
    m=mat('Distant limestone',(.086,.104,.112),mist)
    grid('Headland',230,110,island,m)

for color in [(.064,.079,.019),(.17,.166,.072),(.048,.073,.045)]:
    scrub=[]
    for _ in range(5300 if wide else 2000):
        x,y=(rand(cx-rx,cx+rx),rand(cy-ry,cy+7)) if wide else (rand(22,90),rand(90,143))
        z=terrain(x,y)
        if z<.13: continue
        r=rand(.19,.84)
        if wide:
            r *= 1.25 + .68*sin(.32*x+.1*y)*cos(.4*y)
        scrub.append((x,y,z,r,.77*r,.62*r,rand(0,pi)))
    scatter('Wild olives',mat('Sage and thyme',color,.169),scrub)
def village():
    houses,roofs,windows,trees=[],[],[],[]
    for _ in range(355):
        x,y=rand(35,70),rand(97,133)
        z=terrain(x,y)
        if z<1 or z>10: continue
        if random.random()<.63:
            trees.append((x,y,z+.54,.24,.23,rand(.8,1.93),0))
            continue
        a,b=rand(.53,.96),rand(.57,.91)
        h=rand(.77,1.48)
        houses.append((x,y,z+h-1.18,a,b,1.18,0))
        if random.random()<.56:
            roofs.append((x,y,z+h,a+.06,b+.06,.11,0))
        for dx in [-.5,.5]:
            windows.append((x+a*dx,y-b,z+h-.45,.116,.03,.21,0))
    scatter('Limewashed village',mat('Chalk',(.94,.86,.74),.28),houses,True)
    scatter('Terracotta',mat('Fired clay',(.44,.12,.045),.19),roofs,True)
    scatter('Shutters',mat('Marine blue',(.021,.054,.062),.13),windows,True)
    scatter('Cypresses',mat('Cypress',(.024,.048,.019),.14),trees)
if not wide:
    village()
group('04   •   Dune grass')
if wide:
    import meadow
    meadow.build(ground,shore)
else:
    import grass
    grass.build(ground)
group('05   •   The cove')
import sea
sea.build(shore,wide=wide)
group('06   •   Rowboat | Calypso')
import boat
boat.build()
s.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
s.render.filepath=f'//{name}.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{name}.blend'),compress=True)
from render_coast import render
render(still_only=wide)
