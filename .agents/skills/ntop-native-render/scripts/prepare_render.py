"""List generated native cameras or prepare one orthographic render configuration.

Does not launch nTop, render pixels, or edit a notebook. Output is a new folder.
"""

import argparse
import copy
import json
from pathlib import Path


def prepare(source, output, index):
    source = Path(source).resolve(strict=True)
    config = json.loads(source.read_text(encoding="utf-8-sig"))
    cameras = config.get("cams")
    if not isinstance(cameras, list) or not cameras:
        raise ValueError("Expected a nonempty native 'cams' list; do not guess a new schema")
    if index < 0 or index >= len(cameras):
        raise ValueError("Camera index is outside the generated list")
    camera = cameras[index]
    if camera.get("isPersp") is not False:
        raise ValueError("Choose an orthographic camera for this pilot")
    for key in ("screenWidth", "screenHeight"):
        value = config.get(key)
        if type(value) is not int or value <= 0:
            raise ValueError("Invalid native image dimension: " + key)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    selected = {
        "screenWidth": config["screenWidth"],
        "screenHeight": config["screenHeight"],
        "cams": [copy.deepcopy(camera), copy.deepcopy(camera)],
    }
    render = {
        "camera_config": "camera.json",
        "implicit_resolution": 3,
        "gpu_acceleration": "on",
        "ambient_occlusion": "on",
        "force_transparent": "off",
        "section_cut": [],
        "field_viewer": [],
    }
    for name, value in (("camera.json", selected), ("render.json", render)):
        (output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    return {
        "source": str(source),
        "selected_index": index,
        "view_direction": camera.get("viewDirection"),
        "render_config": str(output / "render.json"),
        "camera_application": "repeat_selected_camera_and_inspect_capture_1",
        "native_render_executed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("camera_config", type=Path)
    parser.add_argument("--index", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.index is None:
        if args.out is not None:
            parser.error("--out requires --index")
        config = json.loads(args.camera_config.read_text(encoding="utf-8-sig"))
        cameras = config.get("cams")
        if not isinstance(cameras, list) or not cameras:
            parser.error("Expected a nonempty native 'cams' list")
        print(json.dumps([
            {"index": i, "isPersp": c.get("isPersp"), "viewDirection": c.get("viewDirection")}
            for i, c in enumerate(cameras)
        ], indent=2))
    else:
        if args.out is None:
            parser.error("--index requires --out")
        print(json.dumps(prepare(args.camera_config, args.out, args.index), indent=2))


if __name__ == "__main__":
    main()
