"""Render five seconds from the saved silvergrass beach main camera."""
from pathlib import Path
import sys
import bpy

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project.parents[1] / 'scripts'))
from render_coast import configure_device

out = project / 'outputs'
bpy.ops.wm.open_mainfile(filepath=str(out / 'silvergrass_beach.blend'))
scene = bpy.context.scene
assert scene.camera.name.startswith('01')
assert not any(o.name.startswith(('Weathered outcrop','Dune headwall')) for o in scene.objects)
configure_device()
settings = scene.render
scene.frame_start, scene.frame_end = 1, 120
settings.fps, settings.fps_base = 24, 1
settings.resolution_x, settings.resolution_y = 1280, 720
settings.resolution_percentage = 100
settings.use_persistent_data = True
scene.cycles.samples = 9
scene.cycles.use_denoising = True
if scene.cycles.device == 'GPU':
    scene.cycles.denoiser = 'OPTIX'
settings.image_settings.media_type = 'VIDEO'
settings.image_settings.file_format = 'FFMPEG'
settings.ffmpeg.format = 'MPEG4'
settings.ffmpeg.codec = 'H264'
settings.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
settings.filepath = '//silvergrass_main_'
bpy.ops.render.render(animation=True)
