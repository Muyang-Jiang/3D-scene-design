"""Build and render a minimal scene to verify the Blender Python environment."""

from pathlib import Path

import bpy
from mathutils import Vector


def create_material(name, color, roughness):
    material = bpy.data.materials.new(name=name)
    material.diffuse_color = (*color, 1.0)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    return material


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    output_dir = Path(__file__).resolve().parents[1] / "outputs"
    output_dir.mkdir(exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    bpy.ops.mesh.primitive_plane_add(size=200)
    floor = bpy.context.object
    floor.name = "Floor"
    floor.data.materials.append(create_material("Floor Grey", (0.32, 0.37, 0.42), 0.85))

    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    cube = bpy.context.object
    cube.name = "Demo Cube"
    cube.data.materials.append(create_material("Cube Blue", (0.025, 0.26, 0.64), 0.3))

    bevel = cube.modifiers.new("Rounded Edges", "BEVEL")
    bevel.width = 0.12
    bevel.segments = 4
    cube.modifiers.new("Weighted Normals", "WEIGHTED_NORMAL")

    bpy.ops.object.camera_add(location=(5, -7, 4.5))
    camera = bpy.context.object
    point_at(camera, (0, 0, 0.9))
    camera.data.lens = 48
    scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(3, -4, 6))
    light = bpy.context.object
    light.name = "Key Light"
    light.data.energy = 1000
    light.data.shape = "DISK"
    light.data.size = 4
    point_at(light, (0, 0, 1))

    scene.world = bpy.data.worlds.new("Studio World")
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Strength"].default_value = 0.35

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "//demo.png"

    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(output_dir / "demo.blend"))
    bpy.ops.render.render(write_still=True)

    print(f"Scene saved: {output_dir / 'demo.blend'}")
    print(f"Render saved: {output_dir / 'demo.png'}")


if __name__ == "__main__":
    main()
