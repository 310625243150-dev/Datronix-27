"""
DATRONIX '27 — Gate C Final Cycles Master Renderer
Renders 30 FPS PNG/EXR sequences to cinematic/.renders/ (git-ignored).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cinematic_scene import build_scene  # noqa: E402


def render_sequence(variant: str, samples: int):
    import bpy  # type: ignore

    scene, _, _ = build_scene(variant, samples=samples)
    scene.frame_start = 1
    scene.frame_end = 225
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = f"cinematic/.renders/{variant}/frame_"
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    render_sequence("desktop", samples=128)
    render_sequence("mobile", samples=96)
