"""Wind-rippled dune meadow with an open track and patches of wildflowers."""
from math import sin, cos, tau
from random import Random

import bpy
import numpy as np

from grass import _material


def build(ground, shore):
    rng = np.random.default_rng(506)
    random = Random(734)
    rand = random.uniform

    def margin(x, y):
        track = abs(x - 1.3 * sin(y * .67)) - .51 - .08 * cos(3 * y)
        beach = shore(x) - 3.4 - y + .29 * sin(2.8 * x) + .14 * cos(5.2 * x)
        return min(track, beach)

    def growth(x, y):
        return (.79 + .17 * sin(x * 2.1 + y) + .11 * cos(3.5 * y - x)
                + .10 * sin(5 * x + 4 * y)) * min(1, max(.3, .4 + margin(x, y)))

    # A low mat of green beneath the tall blades keeps sand in the worn track.
    verts, faces, colors = [], [], []
    stride = 301
    for j in range(101):
        for i in range(stride):
            x, y = i * .1 - 15, j * .1 - 12
            depth = margin(x, y)
            h = min(.032, .22 * (depth - .08))
            verts.append((x, y, ground(x, y) + h))
            tone = rand(.65, 1.15)
            colors.append((.058 * tone, .118 * tone, .018 * tone, 1))
            k = len(verts) - 1
            if i and j and depth > -.2:
                faces.append((k-stride-1, k-stride, k, k-1))
    mat = _material()

    def create(name, coords, indices, pigment, breeze=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(coords, [], indices)
        mesh.update()
        attr = mesh.color_attributes.new(name="Pigment", type="FLOAT_COLOR", domain="POINT")
        attr.data.foreach_set("color", np.asarray(pigment, dtype="f").ravel())
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        if breeze is not None:
            obj.shape_key_add(name="Basis")
            amp, phase = np.asarray(breeze, dtype="f").T
            for index, wave in enumerate(("sin", "cos")):
                key = obj.shape_key_add(name="Sea breeze " + wave)
                key.slider_min = -1
                data = np.asarray(coords, dtype="f").copy()
                data[:, 0] += amp * np.cos(phase + index * tau / 4)
                data[:, 1] += amp * .36 * np.sin(phase + index * tau / 4)
                key.data.foreach_set("co", data.ravel())
                driver = key.driver_add("value").driver
                driver.expression = f"0.72*{wave}((frame-1)*{tau/96})+0.27*{wave}((frame-1)*{tau/38.4})"
        return obj

    create("Dune turf", verts, faces, colors)
    tufts = []
    for _ in range(4900):
        x, y = rand(-15, 15), rand(-12, -2)
        if margin(x, y) > rand(-.08, .13):
            tufts.append((x, y, growth(x, y) * rand(.75, 1.15)))
    x, y, scale = np.repeat(np.array(tufts).T, 38, axis=1)
    n = len(x)
    angle = rng.uniform(0, tau, n)
    radius = rng.uniform(0, .21, n)
    x += radius * np.cos(angle)
    y += radius * np.sin(angle)
    z = np.fromiter((ground(float(a), float(b)) for a, b in zip(x, y)), float) - .04
    height = scale * rng.uniform(.39, .87, n)
    reach = scale * rng.uniform(.06, .39, n)
    dx = np.cos(angle) * reach + height * .19
    dy = np.sin(angle) * reach
    width = rng.uniform(.009, .024, n)
    twist = rng.uniform(-1.3, 1.3, n)
    phase = 1.52 * x + .69 * y + rng.uniform(-.3, .3, n)
    v = np.empty((n, 5, 3), dtype="f")
    wind = np.empty((n, 5, 2), dtype="f")
    rgba = np.ones((n, 5, 4), dtype="f")
    pigment = np.array([[.14,.39,.042], [.26,.46,.044], [.35,.53,.078],
                        [.09,.30,.045], [.49,.51,.084], [.16,.38,.068]])
    tint = pigment[rng.integers(len(pigment), size=n)]
    tint *= (1 + .18*np.sin(x*2+y*3))[:,None]
    for i, (t, side) in enumerate(((0,-1),(0,1),(.58,-.79),(.58,.79),(1,0))):
        a = angle + twist * t
        v[:,i,0] = x + dx*t*t + width*side*np.sin(a)
        v[:,i,1] = y + dy*t*t - width*side*np.cos(a)
        v[:,i,2] = z + height*t - reach*.25*t**3
        wind[:,i,0] = height*.17*t*t
        wind[:,i,1] = phase
        rgba[:,i,:3] = tint*(.19 + t*1.09)
    faces = []
    for j in range(0,n*5,5):
        faces.extend(((j,j+1,j+3,j+2),(j+2,j+3,j+4)))
    create("Wind in the marram", v.reshape(-1,3).tolist(), faces, rgba, wind.reshape(-1,2))

    verts, faces, colors, breeze = [], [], [], []
    for _ in range(165):
        cx, cy, _ = random.choice(tufts)
        petals = random.choice(((1,.94,.73), (1,.92,.78), (1,.56,.026), (1,.124,.077)))
        for _ in range(random.randint(6,14)):
            x, y = random.gauss(cx,.25), random.gauss(cy,.23)
            if margin(x,y) < .08:
                continue
            z = ground(x,y)
            h = growth(x,y)*rand(.75,1.02)
            r = rand(.037,.077)
            phase = 1.52*x + .69*y

            def leaf(dx, dy, dz, color, t=1):
                verts.append((x+dx+.14*h*t, y+dy, z+dz+h*t))
                colors.append((*color,1))
                breeze.append((.17*h*t,phase))

            j = len(verts)
            for t in (0,1):
                for d in (-.004,.004):
                    leaf(d,0,0,(.11,.26,.035),t)
            faces.append((j,j+1,j+3,j+2))
            for k in range(6):
                a = k*tau/6
                j = len(verts)
                for dr, da in ((.18,-.48),(1,-.32),(1,.32),(.18,.48)):
                    leaf(r*dr*cos(a+da),r*dr*sin(a+da),r*dr*(.34+.24*sin(a)),petals)
                faces.append((j,j+1,j+2,j+3))
                leaf(.32*r*cos(a),.32*r*sin(a),.14*r,(.84,.31,.012))
            faces.append(tuple(j+4-5*i for i in reversed(range(6))))
    create("Sea daisies and poppies", verts, faces, colors, breeze)
