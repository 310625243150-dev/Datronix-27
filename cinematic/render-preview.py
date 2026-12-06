"""
DATRONIX '27 — Gate A & Gate B Preview Renderer
Usage:
  blender --background --python cinematic/render-preview.py -- --mode stills
  blender --background --python cinematic/render-preview.py -- --mode animation
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cinematic_scene import build_scene  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["stills", "animation"], default="stills")
    args = parser.parse_args(argv)

    out_dir = Path("reviews/hybrid-cinematic/gate-a")
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.mode == "stills":
        for variant, filename in [
            ("desktop", "01-offline-desktop-hero.png"),
            ("mobile", "02-offline-mobile-hero.png"),
        ]:
            scene, _, _ = build_scene(variant, samples=96)
            scene.render.image_settings.file_format = "PNG"
            scene.render.filepath = str(out_dir / filename)
            import bpy  # type: ignore

            bpy.ops.render.render(write_still=True)
    else:
        scene, _, _ = build_scene("desktop", samples=24)
        scene.render.resolution_x = 960
        scene.render.resolution_y = 540
        scene.frame_start = 1
        scene.frame_end = 225
        scene.render.filepath = "cinematic/.renders/preview_desktop/frame_"
        import bpy  # type: ignore

        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
