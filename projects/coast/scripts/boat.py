"""A clinker-built dinghy with a pair of balanced ash oars."""
import bpy
from math import sin, cos, tau, radians
from mathutils import Vector


def _finish(name, color, worn=None, stretch=(2.5, 23, 40), metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = .52
    if worn:
        coords = nodes.new('ShaderNodeTexCoord')
        coords.location = (-1060, 0)
        scale = nodes.new('ShaderNodeVectorMath')
        scale.location = (-860, 0)
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = stretch
        link(coords.outputs['Object'], scale.inputs[0])
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-660, 0)
        noise.inputs['Scale'].default_value = 1.6
        noise.inputs['Detail'].default_value = 5
        noise.inputs['Roughness'].default_value = .62
        link(scale.outputs[0], noise.inputs[0])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-430, 50)
        stops = ramp.color_ramp.elements
        stops[0].position = .35
        stops[0].color = (*worn, 1)
        stops[1].position = .65
        stops[1].color = (*color, 1)
        stops.new(.41).color = (*(v * .78 for v in color), 1)
        link(noise.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], bsdf.inputs['Base Color'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-380, -230)
        bump.inputs['Strength'].default_value = .34
        bump.inputs['Distance'].default_value = .003
        link(noise.outputs[0], bump.inputs['Height'])
        link(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


def build():
    group = bpy.context.collection
    root = bpy.data.objects.new('Dinghy • swell', None)
    group.objects.link(root)
    ivory = _finish('Saltworn ivory', (.97, .93, .82), (.20, .11, .055))
    trim = _finish('Aegean blue', (.045, .235, .29), (.07, .05, .032))
    oak = _finish('Oiled oak', (.44, .19, .065), (.098, .034, .009))
    ash = _finish('Honey ash', (.71, .415, .16), (.24, .112, .038), (7, 7, 27))
    brass = _finish('Bronze', (.37, .205, .07), metal=.74)
    seam = _finish('Caulking', (.064, .031, .014))
    hemp = _finish('Hemp', (.51, .36, .18))

    def add(name, data, mat):
        obj = bpy.data.objects.new(name, data)
        group.objects.link(obj)
        obj.parent = root
        data.materials.append(mat)
        return obj

    def mesh(name, verts, faces, mat, bevel=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        data.update()
        obj = add(name, data, mat)
        if bevel:
            rounding = obj.modifiers.new('Soft edges', 'BEVEL')
            rounding.width = bevel
            rounding.segments = 2
            obj.modifiers.new('Normals', 'WEIGHTED_NORMAL')
        return obj

    def sweep(name, sections, mat, bevel=0):
        n = len(sections[0])
        verts = [p for ring in sections for p in ring]
        faces = [tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))]
        for i in range(0, len(verts)-n, n):
            for j in range(n):
                a, b = i+j, i+(j+1)%n
                faces.append((a,b,b+n,a+n))
        return mesh(name, verts, faces, mat, bevel)

    def line(name, points, radius, mat):
        data = bpy.data.curves.new(name, 'CURVE')
        data.dimensions = '3D'
        data.bevel_depth = radius
        data.bevel_resolution = 2
        data.use_fill_caps = True
        path = data.splines.new('POLY')
        path.points.add(len(points)-1)
        for p, xyz in zip(path.points, points):
            p.co = (*xyz, 1)
        return add(name, data, mat)

    def hull(t, v, side, offset=0):
        width = .793*(1-.70*t*t+.24*t**3-.06*t**4)*sin(v*1.30)**.72
        return ((1.78+.27*v)*t, side*(width+offset),
                -.26+.11*t*t+v*(.70+.12*t*t-.06*t))

    stations = [i/32 for i in range(-32, 33)]
    for s in (-1, 1):
        for i in range(9):
            a,b = i/9, (i+1)/9
            profile = [(a,.015),(b,0),(b,-.028),(a,-.016)]
            sweep('Lapstrake', [[hull(t,v,s,d) for v,d in profile[::s]]
                                for t in stations], trim if i in (2,3,8) else ivory, .003)
            line('Lap seam', [hull(t,a,s,.001) for t in stations], .0025, seam)
        line('Varnished gunwale', [hull(t,1,s,-.007) for t in stations], .037, oak)
        line('Rub rail', [hull(t,.883,s,.017) for t in stations], .013, ash)
        for i in range(-7,8):
            t = i/8
            line('Bent frame', [hull(t,v/30,s,-.046) for v in range(1,31)], .022, oak)
            for j in range(4,9):
                line('Rivet', [hull(t,(j+.38)/9,s,d) for d in (.006,.013)], .007, brass)

    for j in range(9):
        sweep('Transom', [[hull(1-d,v,s) for s,d in ((-1,0),(1,0),(1,.018),(-1,.018))]
                          for v in (j/9+.002,(j+1)/9)], ivory, .002)
    line('Transom cap', [hull(1,1,s) for s in (-1,1)], .037, oak)
    line('Stem', [(-1.78-.27*v,0,-.15+.88*v) for v in (0,1.16)], .049, oak)
    for i in range(6):
        line('Painter turns', [(-2.062-.004*i+.051*cos(j*tau/30),.051*sin(j*tau/30),
                                .76+.013*i) for j in range(31)], .007, hemp)
    line('Painter', [(-2.09,0,.8),(-2.16,-.05,.74),(-2.19,-.12,.55),
                     (-2.19,-.16,.30),(-2.17,-.17,-.16)], .012, hemp)
    for t in (-.57,-.08,.58):
        width = hull(t,.81,1)[1]-.035
        sweep('Thwart', [[(2*t+u,y,z) for y,z in ((-width,.265),(width,.265),
                                                   (width,.31),(-width,.31))]
                         for u in (-.136,.136)], oak, .008)
    for s in (-1,1):
        # The oars pivot about the bronze rowlocks.
        pivot = Vector(hull(.16,1,s)) + Vector((0,0,.102))
        axis = Vector((.736,s*.631,-.244)).normalized()
        across = Vector((-axis.y,axis.x,0)).normalized()
        normal = axis.cross(across)
        wide = across*.60 + normal*.80
        thin = axis.cross(wide)
        line('Rowlock stem', [pivot+Vector((0,0,z)) for z in (-.12,-.045)], .017, brass)
        line('Rowlock', [pivot+.048*(cos(j*tau/32)*across+sin(j*tau/32)*normal)
                         for j in range(33)], .009, brass)
        def section(x,w,h):
            return [pivot+x*axis+w*cos(j*tau/16)*wide+h*sin(j*tau/16)*thin for j in range(16)]
        profile = [(-1.03,.018,.018),(-.82,.019,.019),(-.79,.034,.034),
                   (0,.029,.029),(.83,.024,.024),(.98,.083,.019),
                   (1.36,.112,.014),(1.42,.099,.012),(1.44,.076,.009)]
        sweep('Ash oar', [section(*dims) for dims in profile], ash, .003)
        sweep('Painted band', [section(x,w,.017) for x,w in ((1.24,.106),(1.306,.111))], trim)
        line('Leather sleeve', [pivot+x*axis for x in (-.117,.12)], .035, seam)

    for f in range(1,194,2):
        t = tau*(f-1)/192
        root.location = (1.25+.043*sin(t), 3.2+.073*cos(2*t),
                         .043*sin(2*t+.5)+.016*cos(5*t+.4))
        root.rotation_euler = (radians(2.3*sin(2*t+.86)+.6*cos(5*t)),
                               radians(1.18*cos(2*t-.62)), radians(22+1.6*sin(t)))
        root.keyframe_insert(data_path='location', frame=f)
        root.keyframe_insert(data_path='rotation_euler', frame=f)
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    return root


if __name__ == '__main__':
    build()
