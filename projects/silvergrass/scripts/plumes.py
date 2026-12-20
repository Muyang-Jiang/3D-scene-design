"""Hand-shaped silvergrass panicles, using curved ribbons for the silky spikelets."""
from math import sin, cos, pi, sqrt
from random import Random
from mathutils import Vector
import bpy
import numpy as np


def color(r,g,b):
    return Vector(((r/255)**2.2,(g/255)**2.2,(b/255)**2.2))


def build(ground):
    rng = Random(809)
    U = rng.uniform
    ivory = color(255,249,229)
    mauve = color(180,167,195)
    straw = color(247,212,139)
    green = color(91,104,45)
    shadow = color(35,64,41)
    vertices, colors, faces = [], [], []
    # Convert composition guides to world space on different planes in the meadow.
    def guide(x, y, distance):
        v = (299-y)/1020
        scale = distance * sqrt(1+.13**2)/(1+.13*v)
        return Vector(((x-516)/1020*scale,distance-10,1.6+(v-.13)*scale/sqrt(1+.13**2)))

    def ribbon(p, q, r, width, start, end, steps, taper=.04, twist=0):
        for i in range(steps+1):
            t = i/steps
            center = p.lerp(q,t).lerp(q.lerp(r,t),t)
            direction = (q-p).lerp(r-q,t)
            sideways = Vector((-direction.z,0,direction.x)).normalized()
            a = twist*t
            edge = (sideways*cos(a)+Vector((0,sin(a),0)))*width*(1-(1-taper)*t*t)
            c = start.lerp(end,t)
            j = len(vertices)
            vertices.extend((tuple(center-edge),tuple(center+edge)))
            colors.extend(((*c,1),(*c,1)))
            if i:
                faces.append((j-2,j-1,j+1,j))

    def tuft(x,y,tx,ty,d,hero=False):
        base, tip = guide(x,y,d), guide(tx,ty,d+U(-.17,.17))
        length = (tip-base).length
        bend = Vector((base.x+(tip.x-base.x)*.35, d-10, tip.z-(tip.z-base.z)*.12))
        lean = (bend.x-base.x)/(bend.z-base.z)
        root = Vector((base.x-base.z*lean*U(.31,.68),d-10+U(-.45,.45),0))
        root.z = ground(root.x,root.y)-.04
        pivot = base - (bend-base)*((base.z-root.z)*.41/(bend.z-base.z))
        pivot.y = (root.y+base.y)/2
        width = d/1020*(1.86 if hero else .87)
        ribbon(root,pivot,base,width,shadow,green.lerp(straw,U(.05,.55)),10,.58)
        ribbon(base,bend,tip,width*.7,straw,ivory,10)
        tint = mauve.lerp(straw,U(.0,.31))
        # Branchlets on the downwind side run farther than those on the lit edge.
        count = 42 if hero else 13
        for side in [1,-1]:
            for k in range(count):
                t = k/count*.98
                origin = base.lerp(bend,t).lerp(bend.lerp(tip,t),t)
                tangent = (bend-base).lerp(tip-bend,t).normalized()
                across = Vector((tangent.z,0,-tangent.x)).normalized()
                spread = U(.15,.245) if side==1 else U(.021,.064)
                if not hero:
                    spread *= 1.18
                extent = length * (.36+.64*sin(pi*t)**.6) * (1-.64*t)
                lateral = across*side*spread*extent
                reach = tangent * min(U(.15,.28)*length,(tip-origin).length+length*.032)
                offset = Vector((0,U(-.09,.09),0))*extent
                end = origin+lateral+reach+offset
                ctrl = origin + reach*.84 + lateral*.28 + offset*.76
                tone = tint.lerp(ivory, min(1,U(-.09,.37)+.53*t))
                if side==-1:
                    tone = ivory.lerp(straw,U(0,.19))
                light = ivory.lerp(straw,U(0,.16))
                w = length*(U(.008,.022) if hero else U(.026,.046))
                ribbon(origin,ctrl,end,w*(1-.57*t),tone,light,5 if hero else 3)
                if hero and k%2==0:
                    ribbon(origin,ctrl+offset*.2,end+lateral*.19,w*.24,tone,ivory,4)
        # Long blade highlights and shaded leaves below the panicles.
        for _ in range(4 if hero else 3):
            sign = rng.choice((1,1,1,-1))
            h = (base.z-root.z)*U(.42,.87)
            dx = h*sign*U(.42,1.52)
            ctrl = root+Vector((dx*.48,U(-.3,.3),h))
            end = root+Vector((dx,U(-.4,.4),h*U(.22,.95)))
            tint = green.lerp(shadow,U(.0,.85))
            lit = green.lerp(straw,U(.03,.86))
            if not hero:
                lit = lit.lerp(green,.68)
            ribbon(root,ctrl,end,U(.009,.022),tint,lit,10,twist=U(-2,2))

    for _ in range(222):
        x = U(-78,1045)
        d = U(9.0,13)
        ty = 246+U(-14,42)+19*sin((x-185)*.007)
        h = U(32,82)
        tuft(x,ty+h,x+h*U(.48,1.23),ty,d)
    for x,y,tx,ty,d in [
        (748,315,845,195,8.1),(855,273,938,151,8.8),(889,319,981,195,8.14),
        (810,314,874,238,7.8),(870,310,940,259,7.72),(879,341,949,287,7.56),
        (638,366,681,323,7.5),(574,369,608,327,7.46),(720,443,841,350,5.56),
        (59,262,164,137,5.12),(113,319,242,154,5.39),(300,275,411,156,5.29),
        (208,293,378,86,4.43),(349,303,496,187,5.78),
        (14,421,135,268,4.82),(87,421,239,285,4.94),
        (197,418,356,242,4.38),(304,423,511,294,4.54),
        (428,408,575,316,4.27),(285,515,398,439,3.94),
    ]:
        tuft(x,y,tx,ty,d,True)
    # Long, overlapping leaves just in front of the flower bed.
    for x,y,cx,cy,tx,ty,w,light in [
        (8,588,145,404,332,406,.009,.51),
        (103,600,206,426,415,530,.008,.91),
        (91,599,90,424,274,306,.005,.3),
        (169,597,189,274,315,171,.004,.53),
        (157,600,200,389,344,572,.009,.94),
        (20,591,54,314,131,198,.005,.45),
        (199,587,36,435,-30,432,.008,.16),
        (232,594,253,477,400,471,.004,.69),
    ]:
        ribbon(guide(x,y,3.64),guide(cx,cy,3.53),guide(tx,ty,3.72),
               w,shadow,green.lerp(straw,light),24,.06,.43)
    mesh = bpy.data.meshes.new("Silvergrass • panicles and leaves")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    pigment = mesh.color_attributes.new(name='Ink',type='FLOAT_COLOR',domain='POINT')
    pigment.data.foreach_set("color",np.asarray(colors,dtype='f').ravel())
    mat = bpy.data.materials.new("Lavender grey and cream")
    mat.diffuse_color = (*ivory,1)
    tree = mat.node_tree
    tree.nodes.clear()
    attr = tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Ink'
    attr.location = (-410,0)
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.location = (-195,0)
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(attr.outputs[0],emit.inputs[0])
    tree.links.new(emit.outputs[0],out.inputs[0])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("Silvergrass • evening breeze",mesh)
    bpy.context.collection.objects.link(obj)
    return obj

