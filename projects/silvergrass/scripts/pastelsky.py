"""A packed, procedural wash of peach, ochre and pale lemon behind the hills."""
import bpy
import numpy as np
from mathutils import Vector


def _wash(width, height):
    rng = np.random.default_rng(2103)
    x = np.linspace(-.1, 1.1, width, dtype='f')[None, :]
    y = np.linspace(.55, -.05, height, dtype='f')[:, None]

    def noise(nx, ny):
        # Smoothly interpolate random pigment concentrations on the paper.
        def axis(n, size):
            a = np.linspace(0, n, size, endpoint=False, dtype='f')
            i = a.astype('i')
            f = a - i.astype('f')
            return i, f*f*(3 - 2*f)
        ix, u = axis(nx, width)
        iy, v = axis(ny, height)
        p = rng.standard_normal((ny+1, nx+1), dtype='f')
        row = p[:, ix]*(1-u) + p[:, ix+1]*u
        return row[iy]*(1-v[:, None]) + row[iy+1]*v[:, None]

    grain = rng.standard_normal((height, width), dtype='f')
    paper = noise(460, 135) + .75*grain
    wet = (noise(13, 8) + .56*noise(29, 16) + .32*noise(62, 28)
           + .24*noise(124, 54) + .16*noise(250, 104) + .08*paper)
    streaks = noise(32, 58) + .52*noise(80, 125) + .35*noise(160, 245)
    rgb = np.full((height, width, 3), (255,239,220), dtype='f')

    def tint(color, amount):
        rgb[:] += (np.array(color, 'f') - rgb)*np.clip(amount, 0, 1)[..., None]

    def bloom(cx, cy, rx, ry):
        return np.exp(-((x-cx)/rx)**2 - ((y-cy)/ry)**2)

    tint((255,208,171), (y-.02)*2.95 + wet*.04)
    tint((255,236,167), .68*bloom(.58, .105, .36, .29))
    tint((255,254,198), .81*bloom(.56,.205,.123,.112))
    tint((255,166,73), .95*bloom(.552, .292,.155,.048))
    # Dry-edged washes and thin broken cloud strokes.
    def stroke(cx, cy, w, h, slope, strength, color):
        offset = y - cy - slope*(x-cx) + .004*wet + .002*streaks
        shape = 1 - ((x-cx)/w)**2 - (offset/h)**2
        ink = shape + .33*wet + .17*streaks
        tint(color, np.clip(ink*1.65, 0, 1)*strength)

    for args in [
        (.12,.209,.28,.085,.13,.29,(250,185,138)),
        (.22,.071,.080,.017,.14,.43,(241,168,135)),
        (.265,.061,.077,.008,-.12,.28,(255,189,122)),
        (.31,.085,.037,.003,.02,.50,(255,250,217)),
        (.42,.174,.095,.021,.23,.55,(255,183,113)),
        (.45,.166,.058,.005,.14,.82,(255,245,185)),
        (.408,.208,.067,.012,.19,.42,(247,142,93)),
        (.49,.212,.045,.006,.07,.69,(255,247,187)),
        (.776,.202,.252,.063,-.35,.30,(251,171,123)),
        (.812,.142,.095,.009,-.07,.37,(239,148,106)),
        (.746,.089,.036,.012,-.39,.23,(251,183,111)),
        (.675,.241,.108,.019,-.32,.46,(255,171,86)),
        (.367,.267,.15,.01,.11,.24,(247,149,128)),
        (.57,.288,.18,.008,.0,.31,(255,133,61)),
    ]:
        stroke(*args)

    radius = np.hypot(x-.55, (y-.295)*9/16)
    tint((255,239,132), .87*np.exp(-(radius/.033)**2))
    tint((255,255,221), (.023 - radius + .00032*paper)/.002)
    rgb += (wet*1.6 + paper*1.13)[...,None]
    rgba = np.ones((height,width,4), dtype='f')
    rgba[:,:,:3] = np.clip(rgb / 255, 0, 1)
    return rgba


def build():
    width, height = 2048, 576
    image = bpy.data.images.new("Pigment • apricot sunset", width, height, alpha=False)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(_wash(width,height).ravel())
    image.update()
    image.pack()

    camera = bpy.context.scene.camera
    camera.data.clip_end = max(camera.data.clip_end, 600)
    depth = 410
    corners = [(-.1,.55), (1.1,.55), (1.1,-.05), (-.1,-.05)]
    verts = [camera.location + camera.rotation_euler.to_matrix() @
             Vector(((u-.5)*depth, (.5-v)*depth*9/16, -depth)) for u,v in corners]
    mesh = bpy.data.meshes.new("Sky • horizon backdrop")
    mesh.from_pydata(verts, [], [(0,1,2,3)])
    uv = mesh.uv_layers.new()
    for loop, point in zip(uv.data, [(0,0),(1,0),(1,1),(0,1)]):
        loop.uv = point
    sky = bpy.data.objects.new("Sky • evening wash", mesh)
    bpy.context.collection.objects.link(sky)
    material = bpy.data.materials.new("Watercolour • peach and lemon")
    tree = material.node_tree
    tree.nodes.clear()
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-520,0)
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (-190,0)
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(tex.outputs[0], emission.inputs[0])
    tree.links.new(emission.outputs[0], output.inputs[0])
    mesh.materials.append(material)
    sky.visible_diffuse = sky.visible_shadow = False
    return sky
