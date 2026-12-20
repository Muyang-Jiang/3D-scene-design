"""Small, wind-driven waves and shallow-water foam for Cycles."""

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
    edge = math("ADD", d, math("MULTIPLY", z, 10.5, -1720, 580), -1480, 800)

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
    color = ramp(depth, [(0, (0.132, 0.46, 0.39)), (0.18, (0.039, 0.26, 0.24)),
                         (0.58, (0.014, 0.136, 0.17)), (1, (0.009, 0.068, 0.098))],
                 -740, 1240)
    water = node("BsdfPrincipled", -360, 1200, **{"Base Color": color,
                 "Roughness": 0.089, "IOR": 1.333, "Normal": normal})
    clear = ramp(depth, [(0, (0.53,)*3), (0.13, (0.21,)*3), (0.38, (0,)*3)],
                 -410, 1650)
    shallow = node("MixShader", 70, 1550, Fac=clear)
    plug(shallow.inputs[1], water.outputs[0])
    plug(shallow.inputs[2], node("BsdfTransparent", -130, 1430,
                                 Color=(0.57, 0.95, 0.92, 1)).outputs[0])

    # Two broken bands of foam with denser white lace at the swash line.
    jitter = math("MULTIPLY", large, 0.22, -1280, 320)
    swash = math("ADD", edge, jitter, -1040, 730)
    bands = ramp(swash, [(0, (0.96,)*3), (0.15, (0.82,)*3), (0.23, (0.52,)*3),
                         (0.46, (0.33,)*3), (0.72, (0.54,)*3), (0.86, (0.31,)*3),
                         (1, (0,)*3)], -790, 750)
    bubbles = math("ADD", math("MULTIPLY", large, 0.58, -1040, 220),
                   math("MULTIPLY", fine, 0.42, -1040, 30), -790, 240)
    density = math("SUBTRACT", bands, bubbles, -490, 520)
    foam = math("MULTIPLY_ADD", density, 6.0, -270, 520)
    foam.node.inputs[2].default_value = 0.33
    foam.node.use_clamp = True
    ivory = node("BsdfDiffuse", 0, 480, Color=(0.94, 0.97, 0.94, 1), Normal=normal)
    mix = node("MixShader", 390, 1010, Fac=foam)
    plug(mix.inputs[1], shallow.outputs[0])
    plug(mix.inputs[2], ivory.outputs[0])
    node("OutputMaterial", 620, 1010, Surface=mix.outputs[0])
    return mat


def build(shore, *, wide=False):
    # Expand grid spacing with camera distance. A final skirt meets the horizon.
    rows = []
    y = -1.45
    while y < 1200:
        rows.append(y)
        y += 0.043 + 0.00068 * max(0, y)**2
    rows.append(18000)
    cols = 741 if wide else 401
    verts, distances, faces = [], [], []
    for j, y in enumerate(rows):
        for i in range(cols):
            width = (26 + 1.22 * y) if wide else (10 + 0.73 * y)
            x = (i / (cols - 1) * 2 - 1) * width
            coast = shore(x) if y < 32 else 0
            yy = y + coast * exp(-max(0, y) / 8)
            verts.append((x, yy, 0))
            distances.append(yy - coast)
            if i and j:
                k = len(verts) - 1
                faces.append((k - cols - 1, k - cols, k, k - 1))
    mesh = bpy.data.meshes.new("Wave grid")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.attributes.new("From shore", "FLOAT", "POINT").data.foreach_set("value", distances)
    sea = bpy.data.objects.new("Sea | Coastal swell", mesh)
    bpy.context.collection.objects.link(sea)
    mesh.materials.append(_surface())

    sea.shape_key_add(name="Still sea")
    # Quadrature pairs animate traveling waves without handlers or external caches.
    for idx, (kx, ky, height, cycles, phase) in enumerate((
            (0.46, 3.17, 0.043, 2, 0.5),
            (-2.25, 7.4, 0.014, 4, 1.83),
            (5.4, 12.2, 0.006, 5, 0.0))):
        a, b = [], []
        for (x, y, _), distance in zip(verts, distances):
            h = height * min(1, max(0.46, 0.56 + distance * 0.44))
            h *= min(1, 45 / (1 + abs(y)))
            angle = kx*(x-1.25) + ky*(y-3.2) + phase + 0.53*sin(1.26*(x-1.25) + 0.64*(y-3.2))
            a.extend((x, y, h*sin(angle)))
            b.extend((x, y, h*cos(angle)))
        for coords, fn in ((a, "cos"), (b, "sin")):
            key = sea.shape_key_add(name=f"Swell {idx+1} {fn}", from_mix=False)
            key.data.foreach_set("co", coords)
            key.slider_min = -1
            key.driver_add("value").driver.expression = f"{fn}((frame-1)*{cycles*2*pi/192})"
    return sea


