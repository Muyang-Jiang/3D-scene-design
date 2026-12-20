"""Export the latest Silvergrass scene as a portable, static glTF 2.0 model.

Run with scripts/run_blender.ps1 -Script projects/silvergrass/scripts/export_glb.py.
The source blend is never saved or modified on disk.
"""
from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "outputs"
bpy.ops.wm.open_mainfile(filepath=str(out / "silvergrass_beach.blend"))
scene = bpy.context.scene
scene.frame_set(1)

def pbr(mat, attribute=None, roughness=.8):
    tree = mat.node_tree
    tree.nodes.clear()
    shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    if attribute:
        color = tree.nodes.new("ShaderNodeVertexColor")
        color.layer_name = attribute
        tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    mat.use_backface_culling = False

# Preserve the existing vertex pigments; replace Blender-only translucent and bump nodes.
for mat in bpy.data.materials:
    if mat.name.startswith("Dune soil"):
        pbr(mat, "Albedo")
    elif mat.name.startswith("Meadow"):
        pbr(mat, "Leaf color")
    elif mat.name.startswith("Silvergrass"):
        pbr(mat, "Silvergrass color")

# Bake the first frame's shape-key deformation once for each shared mesh.
seen = set()
for obj in scene.objects:
    if obj.type != "MESH" or obj.data in seen:
        continue
    data = obj.data
    seen.add(data)
    if not data.shape_keys:
        continue
    keys = data.shape_keys.key_blocks
    base = np.empty(len(data.vertices)*3, dtype=np.float32)
    keys[0].data.foreach_get("co", base)
    coords = base.copy()
    tmp = np.empty_like(base)
    for key in list(keys)[1:]:
        key.data.foreach_get("co", tmp)
        coords += key.value * (tmp - base)
    obj.shape_key_clear()
    data.vertices.foreach_set("co", coords)
    data.update()

# The source ocean uses layered procedural shaders. Reproduce its principal
# jade-to-blue gradient and irregular foam bands as portable vertex colors.
sea = next(o for o in scene.objects if o.type == "MESH" and o.data.attributes.get("From shore"))
mesh = sea.data
xyz = np.empty(len(mesh.vertices)*3, dtype=np.float32)
mesh.vertices.foreach_get("co", xyz)
x, y, z = xyz.reshape(-1, 3).T
d = np.empty(len(mesh.vertices), dtype=np.float32)
mesh.attributes["From shore"].data.foreach_get("value", d)
optical = np.clip(.052*d + .035*np.sin(.23*x+.9*y) + .025*np.cos(.47*x-.32*y), 0, 1)
stops = [0, .14, .28, .43, .67, 1]
colors = np.array([[.41,.79,.58],[.15,.67,.49],[.035,.51,.37],[.008,.335,.26],[.004,.183,.168],[.004,.078,.092]])
rgb = np.stack([np.interp(optical, stops, colors[:,i]) for i in range(3)], axis=1)
w = d + .25*np.sin(1.9*x+.51*y) + .13*np.sin(5.1*x-3.3*y)
crest = np.exp(-((w-3.25)/.45)**2)
edge = np.exp(-((w+.7)/.52)**2)
lace = np.maximum(0,np.sin(6.9*x+3*y)*np.cos(9*y-1.6*x)+.18*np.sin(23*x+13*y))
foam = np.clip(crest*.90 + edge*.40 + lace*.65*np.exp(-((d-1.2)/2.1)**2),0,1)
rgb = rgb*(1-foam[:,None]) + np.array([.93,.98,.96])*foam[:,None]
rgba = np.ones((len(mesh.vertices),4), dtype=np.float32)
rgba[:,:3] = rgb
attr = mesh.color_attributes.new(name="Web ocean color", type="FLOAT_COLOR", domain="POINT")
attr.data.foreach_set("color", rgba.ravel())
pbr(mesh.materials[0], attr.name, .44)

# Export visible meshes only, excluding the physics collision proxy, cameras and light.
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type == "MESH" and not obj.hide_render:
        obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(out / "silvergrass.glb"), export_format="GLB",
    use_selection=True, export_cameras=False, export_lights=False,
    export_animations=False, export_morph=False, export_current_frame=True,
    export_vertex_color="MATERIAL", export_texcoords=False,
)
print("Exported:", out / "silvergrass.glb")
