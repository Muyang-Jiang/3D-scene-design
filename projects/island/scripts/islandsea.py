"""A full circular sea around a star-shaped Mediterranean island."""

from math import exp, sin, cos, pi
import bpy


def _surface():
    mat = bpy.data.materials.new("Sea | Jade shallows to open water")
    mat.use_nodes = True
    mat.diffuse_color = (0.05, 0.33, 0.38, 1)
    graph = mat.node_tree
    graph.nodes.clear()

    def plug(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            graph.links.new(value, socket)
        else:
            socket.default_value = value

    def node(name, x, y, **inputs):
        n = graph.nodes.new("ShaderNode" + name)
        n.location = x, y
        for key, value in inputs.items():
            plug(n.inputs[key], value)
        return n

    def math(op, a, b, x, y):
        n = node("Math", x, y)
        n.operation = op
        plug(n.inputs[0], a)
        plug(n.inputs[1], b)
        return n.outputs[0]

    def ramp(f, stops, x, y):
        n = node("ValToRGB", x, y, Fac=f)
        cr = n.color_ramp
        cr.elements.remove(cr.elements[1])
        for i, (p, rgb) in enumerate(stops):
            e = cr.elements.new(p) if i else cr.elements[0]
            e.position = p
            e.color = (*rgb, 1)
        return n.outputs[0]

    p = node("NewGeometry", -2200, 500).outputs["Position"]
    attr = node("Attribute", -2200, 800)
    attr.attribute_name = "From shore"
    d = attr.outputs["Fac"]
    # Estimate the distance to the moving edge from the local water height.
    z = node("SeparateXYZ", -1940, 520, Vector=p).outputs["Z"]
    edge = math("ADD", d, math("MULTIPLY", z, 11.76, -1720, 580), -1480, 800)

    # Moving 4D turbulence keeps the reflections shifting even between crests.
    stretch = node("VectorMath", -1920, -100)
    stretch.operation = "MULTIPLY"
    plug(stretch.inputs[0], p)
    plug(stretch.inputs[1], (0.55, 1, 0.4))

    def ripple(scale, speed, y):
        n = node("TexNoise", -1660, y)
        n.noise_dimensions = "4D"
        plug(n.inputs["Vector"], stretch.outputs[0])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 1.5
        n.inputs["W"].driver_add("default_value").driver.expression = f"{speed*30.56} * sin((frame-1)*{2*pi/192})"
        return n.outputs["Fac"]

    large = ripple(6.8, 0.024, 230)
    fine = ripple(31, 0.053, -250)
    bump = node("Bump", -1350, -310, Height=fine, Distance=0.0036, Strength=0.7)
    normal = node("Bump", -1080, -310, Height=large, Distance=0.019,
                  Strength=0.88, Normal=bump.outputs[0]).outputs[0]

    depth = math("MULTIPLY", d, 0.06, -1040, 1210)
    color = ramp(depth, [(0, (0.21, 0.64, 0.56)), (0.18, (0.074, 0.44, 0.39)),
                         (0.58, (0.033, 0.235, 0.31)), (1, (0.027, 0.122, 0.196))],
                 -740, 1240)
    water = node("BsdfPrincipled", -360, 1200, **{"Base Color": color,
                 "Roughness": 0.101, "IOR": 1.333, "Normal": normal})
    clear = ramp(depth, [(0, (0.44,)*3), (0.13, (0.21,)*3), (0.38, (0,)*3)],
                 -410, 1650)
    shallow = node("MixShader", 70, 1550, Fac=clear)
    plug(shallow.inputs[1], water.outputs[0])
    plug(shallow.inputs[2], node("BsdfTransparent", -130, 1430,
                                 Color=(0.57, 0.95, 0.92, 1)).outputs[0])

    # Spread white water over the beach and break a second wave behind it.
    eddies = ripple(1.75, 0.016, -690)
    jitter = math("SUBTRACT", eddies, 0.5, -1350, 415)
    offset = math("MULTIPLY", jitter, 0.85, -1260, 630)
    swash = math("MULTIPLY", math("ADD", edge, offset, -1040, 730),
                 1/2.35, -860, 690)
    bands = ramp(swash, [(0, (0.95,)*3), (0.084, (0.83,)*3), (0.146, (0.62,)*3),
                         (0.244, (0.53,)*3), (0.39, (0.43,)*3), (0.59, (0.28,)*3),
                         (0.67, (0.68,)*3), (0.73, (0.545,)*3), (0.88, (0.36,)*3),
                         (1, (0,)*3)], -660, 825)
    cells = node("TexVoronoi", -1360, -710)
    cells.feature = "DISTANCE_TO_EDGE"
    plug(cells.inputs["Vector"], stretch.outputs[0])
    cells.inputs["Scale"].default_value = 8.5
    web = math("MULTIPLY", cells.outputs["Distance"], 0.57, -1030, -660)
    bubbles = math("ADD", math("MULTIPLY", large, 0.52, -1040, 220),
                   math("MULTIPLY", fine, 0.34, -1040, 30), -790, 240)
    pattern = math("ADD", bubbles, web, -560, 270)
    density = math("SUBTRACT", bands, pattern, -345, 520)
    foam = math("MULTIPLY_ADD", density, 10.0, -120, 520)
    foam.node.inputs[2].default_value = 0.36
    foam.node.use_clamp = True
    ivory = node("BsdfPrincipled", 130, 500, **{
        "Base Color": (0.97, 1, 1, 1), "Roughness": 0.6, "Normal": normal,
        "Emission Color": (0.95, 0.98, 1, 1), "Emission Strength": 0.64})
    mix = node("MixShader", 490, 1010, Fac=foam)
    plug(mix.inputs[1], shallow.outputs[0])
    plug(mix.inputs[2], ivory.outputs[0])
    node("OutputMaterial", 720, 1010, Surface=mix.outputs[0])
    return mat


def build(inland):
    # Solve for the actual coastline, with more samples along the northern bay.
    rays = []
    cols = 1000
    for i in range(cols):
        t = 2*pi*i/cols
        theta = t - 0.45*sin(t)
        dx, dy = sin(theta), cos(theta)
        lo, hi = 0, 72
        for _ in range(17):
            mid = (lo + hi)/2
            if inland(dx*mid, dy*mid-29) > 0:
                lo = mid
            else:
                hi = mid
        rays.append((dx, dy, (lo + hi)/2))

    offsets = []
    r = -1.5
    while r < 1800:
        offsets.append(r)
        r += 0.098 + 0.0011 * max(0, r)**2
    offsets.append(8000)
    verts, distances, faces = [], [], []
    for j, depth in enumerate(offsets):
        for i, (dx, dy, coast) in enumerate(rays):
            x, y = dx*(coast+depth), dy*(coast+depth)-29
            d = -inland(x, y)
            # Thin sheet washing onto the sand.
            z = (.035 + .009*sin(x*4+y*2) + .006*cos(7*y-1.8*x)) * exp(-max(0,d)**2)
            verts.append((x, y, z))
            distances.append(d)
            if j:
                a = j*cols + i
                b = j*cols + (i+1)%cols
                faces.append((a-cols, b-cols, b, a))
    mesh = bpy.data.meshes.new("Offshore wave grid")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.attributes.new("From shore", "FLOAT", "POINT").data.foreach_set("value", distances)
    sea = bpy.data.objects.new("Island | Turquoise sea", mesh)
    bpy.context.collection.objects.link(sea)
    mesh.materials.append(_surface())

    sea.shape_key_add(name="Still sea")
    # Shore-following waves merge into oblique wind waves beyond the surf.
    for idx, (kx, ky, height, cycles, phase) in enumerate((
            (0.46, 2.58, 0.048, 2, 0.5), (-1.8, 5.4, 0.014, 4, 1.83))):
        a, b = [], []
        for (x, y, z), d in zip(verts, distances):
            h = height * min(1, max(0.54, 0.6 + d * 0.25)) * min(1, 42/(1+abs(d)))
            offshore = kx*x + ky*y + phase + 0.45*sin(1.26*x + 0.64*y)
            breaker = 1.28*d + 0.77*sin(x*0.99) + phase
            w = exp(-0.21 * max(0, d)**2)
            a.extend((x, y, z + h*((1-w)*sin(offshore) + w*sin(breaker))))
            b.extend((x, y, z + h*((1-w)*cos(offshore) + w*cos(breaker))))
        for coords, fn in ((a, "cos"), (b, "sin")):
            key = sea.shape_key_add(name=f"Swell {idx+1} {fn}", from_mix=False)
            key.data.foreach_set("co", coords)
            key.slider_min = -1
            key.driver_add("value").driver.expression = f"{fn}((frame-1)*{cycles*2*pi/192})"
    return sea
