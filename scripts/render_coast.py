"""Render the current coast scene with OptiX where available, otherwise CPU."""
import os

import bpy


def configure_device():
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons['cycles'].preferences
    if 'OPTIX' in [item[0] for item in prefs.get_device_types(bpy.context)]:
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == 'OPTIX'
        if any(device.use for device in prefs.devices):
            scene.cycles.device = 'GPU'


def render(*, still_only=False):
    configure_device()
    scene = bpy.context.scene
    mode = None if still_only else os.getenv('COAST_MODE')
    settings = scene.render
    if mode == 'test':
        settings.resolution_percentage = 50
        scene.cycles.samples = 6
        settings.filepath = '//test.png'
    if mode == 'movie':
        settings.resolution_percentage = 50
        settings.use_persistent_data = True
        scene.cycles.samples = 5
        settings.image_settings.media_type = 'VIDEO'
        settings.image_settings.file_format = 'FFMPEG'
        settings.ffmpeg.format = 'MPEG4'
        settings.ffmpeg.codec = 'H264'
        settings.ffmpeg.constant_rate_factor = 'HIGH'
        settings.filepath = '//coast'
        bpy.ops.render.render(animation=True)
    else:
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    render()
