"""Open coast with a travelling breaker and a thin swash sheet."""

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
    depth_bias = math("MULTIPLY", d, -1.05, -2020, 910)
    shallow_mask = math("ADD", depth_bias, 1., -1810, 910)
    shallow_mask.node.use_clamp = True
    thin_sheet = math("MULTIPLY", z, shallow_mask, -1610, 960)
    edge = math("ADD", d, math("MULTIPLY", thin_sheet, 15.38, -1500, 580), -1280, 800)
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

    large = ripple(4.6, 0.024, 230)
    fine = ripple(23, 0.053, -250)
    bump = node("Bump", -1350, -310, Height=fine, Distance=0.005, Strength=0.72)
    normal = node("Bump", -1080, -310, Height=large, Distance=0.032,
                  Strength=0.88, Normal=bump.outputs[0]).outputs[0]

    # Stationary submerged sandbars beneath slowly shifting ribbons of light.
    bed = node("TexNoise", -2180, 1810, Vector=p, Scale=.132, Detail=3.3,
               Roughness=.57, Distortion=.38).outputs["Fac"]
    ribbons = ripple(.56, .007, -1440)
    shoals = math("MULTIPLY", math("SUBTRACT", bed, .5, -1930, 1710),
                  .93, -1710, 1760)
    currents = math("MULTIPLY", math("SUBTRACT", ribbons, .5, -1930, 1410),
                    .38, -1710, 1450)
    depth = math("MULTIPLY", d, .052, -1480, 1180)
    relief = math("ADD", shoals, currents, -1480, 1690)
    optical = math("ADD", depth, relief, -1200, 1490)
    color = ramp(optical, [(0, (.41, .79, .58)), (.14, (.15, .67, .49)),
                           (.28, (.035, .51, .37)), (.43, (.008, .335, .26)),
                           (.67, (.004, .183, .168)), (1, (.004, .078, .092))],
                 -880, 1400)

    # Refracted light filaments. Distort the cell boundaries with the ripples
    # and let the pattern disappear as the sandy bottom drops out of view.
    warp = node("VectorMath", -1510, 2300)
    warp.operation = "SCALE"
    plug(warp.inputs[0], large.node.outputs["Color"])
    plug(warp.inputs["Scale"], .21)
    coords = node("VectorMath", -1290, 2350)
    coords.operation = "ADD"
    plug(coords.inputs[0], stretch.outputs[0])
    plug(coords.inputs[1], warp.outputs[0])
    caustic = node("TexVoronoi", -1080, 2350)
    caustic.feature = "DISTANCE_TO_EDGE"
    plug(caustic.inputs["Vector"], coords.outputs[0])
    plug(caustic.inputs["Scale"], 2.55)
    focus = ramp(caustic.outputs["Distance"], [(0, (.26,)*3), (.035, (.103,)*3),
                 (.093, (0,)*3)], -860, 2270)
    visible = ramp(depth, [(0, (.06,)*3), (.16, (1,)*3), (.62, (0,)*3)],
                   -860, 1900)
    lace = math("MULTIPLY", focus, visible, -520, 2130)
    glow = math("ADD", lace, .105, -325, 2150)
    water = node("BsdfPrincipled", -360, 1200, **{"Base Color": color,
                 "Emission Color": color, "Emission Strength": glow,
                 "Roughness": .082, "IOR": 1.333, "Normal": normal})
    clear = ramp(depth, [(0, (.79,)*3), (.085, (.42,)*3), (.24, (.09,)*3),
                         (.34, (0,)*3)],
                 -410, 1650)
    shallow = node("MixShader", 70, 1550, Fac=clear)
    plug(shallow.inputs[1], water.outputs[0])
    plug(shallow.inputs[2], node("BsdfTransparent", -130, 1430,
                                 Color=(0.81, 0.98, 0.88, 1)).outputs[0])

    # Spread white water over the beach and break a second wave behind it.
    eddies = ripple(.87, 0.016, -690)
    jitter = math("SUBTRACT", eddies, 0.5, -1350, 415)
    offset = math("MULTIPLY", jitter, 2.5, -1260, 630)
    # From shore is carried along with the moving crest. A second, larger
    # eddy scale breaks up the foam between the front and the breaking wave.
    streak = ripple(.38,.009,-1020)
    swash = math("MULTIPLY", math("ADD", edge, offset, -1040, 730),
                 1/5.45, -860, 690)
    bands = ramp(swash, [(0, (.575,)*3), (.038, (.56,)*3), (.094, (.41,)*3),
                         (.27, (.376,)*3), (.45, (.465,)*3), (.56, (.571,)*3),
                         (.61, (.692,)*3), (.677, (.517,)*3), (.83, (.26,)*3),
                         (1, (0,)*3)], -660, 825)
    holes = math("SUBTRACT", streak, .5, -1030, -950)
    bands = math("ADD", bands, math("MULTIPLY",holes,.96,-790,-950),-420,790)
    cells = node("TexVoronoi", -1360, -710)
    cells.feature = "DISTANCE_TO_EDGE"
    plug(cells.inputs["Vector"], coords.outputs[0])
    cells.inputs["Scale"].default_value = 5.75
    web = math("MULTIPLY", cells.outputs["Distance"], .91, -1030, -660)
    bubbles = math("ADD", math("MULTIPLY", large, 0.53, -1040, 220),
                   math("MULTIPLY", fine, 0.25, -1040, 30), -790, 240)
    pattern = math("ADD", bubbles, web, -560, 270)
    density = math("SUBTRACT", bands, pattern, -345, 520)
    foam = math("MULTIPLY_ADD", density, 7.7, -120, 520)
    foam.node.inputs[2].default_value = 0.36
    foam.node.use_clamp = True
    ivory = node("BsdfPrincipled", 130, 500, **{
        "Base Color": (0.97, 1, 1, 1), "Roughness": 0.6, "Normal": normal,
        "Emission Color": (0.95, 0.98, 1, 1), "Emission Strength": 0.36})
    mix = node("MixShader", 490, 1010, Fac=foam)
    plug(mix.inputs[1], shallow.outputs[0])
    plug(mix.inputs[2], ivory.outputs[0])
    # Small facets catch the warm sky only when facing the reflection path.
    view = p.node.outputs["Incoming"]
    half = node("VectorMath", -240, 2730)
    half.operation = "ADD"
    plug(half.inputs[0], view)
    plug(half.inputs[1], (-.176, .979, .103))
    unit = node("VectorMath", -20, 2730)
    unit.operation = "NORMALIZE"
    plug(unit.inputs[0], half.outputs[0])
    facing = node("VectorMath", 210, 2730)
    facing.operation = "DOT_PRODUCT"
    plug(facing.inputs[0], unit.outputs[0])
    plug(facing.inputs[1], normal)
    sheen = math("POWER", math("MAXIMUM",facing.outputs[1],0.,425,2750), 24.,645,2750)
    facets = math("POWER", large, 9., 210, 2280)
    flecks = math("MULTIPLY",facets,sheen,650,2290)
    shine = node("Emission", 850, 1600, Color=(1, .895, .67, 1),
                 Strength=math("MULTIPLY", flecks, 23., 830, 1970))
    final = node("AddShader", 1100, 1200)
    plug(final.inputs[0], mix.outputs[0])
    plug(final.inputs[1], shine.outputs[0])
    node("OutputMaterial", 1320, 1200, Surface=final.outputs[0])
    return mat


def build(shore):
    """Regular nearshore topology, broad horizon skirt only in deep water."""
    rows = [-3 + j * .09 for j in range(177)]
    while rows[-1] < 1150:
        rows.append(rows[-1] + .12 + .003*(rows[-1]-10)**2)
    rows.append(6000)
    nx = 841
    verts, faces, distances = [], [], []
    for j, d in enumerate(rows):
        for i in range(nx):
            p = i/(nx-1)*2-1
            x = p*56 + p**35*(2*max(0,d-12)+1250)
            shore_y = shore(max(-52,min(52,x)))
            y = d + shore_y*exp(-max(0,d-9)/15)
            # The crest is oblique and varies along the shore.
            off = .48*sin(x*.62)+.22*cos(x*1.37)+.17*sin(.28*x+1.9)
            cross = d+off
            crest = .106+.033*sin(1.2*x)+.025*cos(.45*x+2)
            z = .031*exp(-.4*max(d,0)**2)+crest*exp(-((cross-3.25)/.61)**2)
            z += (.007*sin(3.6*x)+.004*cos(6*x+3*d))*exp(-max(d,0)**2)
            k=len(verts)
            verts.append((x,y,z))
            distances.append(d + off*exp(-((d-3.3)/2)**2) + max(0,abs(x)-52))
            if i and j:
                faces.append((k-nx-1,k-nx,k,k-1))
    mesh=bpy.data.meshes.new("Beach • swash grid")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.polygons.foreach_set("use_smooth",[True]*len(faces))
    mesh.attributes.new("From shore","FLOAT","POINT").data.foreach_set("value",distances)
    ob=bpy.data.objects.new("Surf • shoreward ripples",mesh)
    bpy.context.collection.objects.link(ob)
    mesh.materials.append(_surface())
    ob.shape_key_add(name="Basis")
    for idx,(kx,ky,amp,cycles) in enumerate(((.23,1.54,.033,2),(-1.03,3.25,.014,4))):
        a,b=[],[]
        for (x,y,z),d in zip(verts,distances):
            t=kx*x+ky*y+.79*sin(x*.7+y*.52)+1.25*cos(x*.52-y*.47)+.29*sin(1.41*x+y)
            # Cross seas share each temporal frequency, so the waves
            # interfere in short groups without adding more shape keys.
            t2=(-1.24-idx)*x+(.8+idx*1.23)*y+.79*sin(.87*y+.59*x)
            t3=(1.27+idx*2)*x+(1.19+.95*idx)*y+.64*cos(1.3*x-y)
            h=amp*min(1,50/(1+abs(d)))*min(1,.42+.18*max(d,0))
            surge=.65*exp(-((d-3.25)/2)**2) if idx==0 else 0
            a.extend((x,y,z+h*(.77*sin(t)+.52*sin(t2)+.43*sin(t3))))
            b.extend((x,y+surge,z+h*(.77*cos(t)+.52*cos(t2)+.43*cos(t3))))
        for coords,fn in ((a,'cos'),(b,'sin')):
            key=ob.shape_key_add(name=f'Swell {idx+1} {fn}',from_mix=False)
            key.data.foreach_set('co',coords)
            key.slider_min=-1
            key.driver_add('value').driver.expression=f'{fn}((frame-1)*{cycles*2*pi/192})'
    return ob


