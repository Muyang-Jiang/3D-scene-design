"""Check animation after reopening the saved file in Blender background mode."""
from pathlib import Path

import bpy

folder = Path(__file__).resolve().parents[1] / "outputs"
bpy.ops.wm.open_mainfile(filepath=str(folder / "coast.blend"))
scene = bpy.context.scene
assert scene.frame_end == 192 and scene.render.fps == 24
assert scene.camera and scene.render.engine == "CYCLES"
boat = scene.objects["Dinghy • swell"]
sea = scene.objects["Sea | Coastal swell"]
grass = scene.objects["Dune grasses • travelling breeze"]


def snapshot(frame):
    scene.frame_set(frame)
    keys = lambda obj: tuple(k.value for k in obj.data.shape_keys.key_blocks[1:])
    ripples = tuple(n.inputs["W"].default_value for n in sea.data.materials[0].node_tree.nodes
                    if n.type == "TEX_NOISE")
    return {
        "boat": tuple(boat.location) + tuple(boat.rotation_euler),
        "sea": keys(sea),
        "ripples": ripples,
        "grass": keys(grass),
    }


start, mid, end = map(snapshot, (1, 37, 193))
for part, values in start.items():
    motion = max(abs(a - b) for a, b in zip(values, mid[part]))
    error = max(abs(a - b) for a, b in zip(values, end[part]))
    print(part, "motion", motion, "loop error", error)
    assert motion > 0.001 and error < 0.00001, part
print("Scene loop verified.")
