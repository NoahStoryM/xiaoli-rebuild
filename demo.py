"""Build and independently reopen the original synthetic demonstration."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def load_cue(path):
    with path.open("rb") as stream:
        data = stream.read(16385)
    if len(data) > 16384:
        raise ValueError("cue exceeds 16 KiB")
    cue = json.loads(data)
    if not isinstance(cue, dict) or set(cue) != {"format", "fps", "frame_count", "keys"}:
        raise ValueError("expected format, fps, frame_count, keys")
    if cue["format"] != "rebuild-demo-cue/v1" or type(cue["fps"]) is not int or cue["fps"] != 24:
        raise ValueError("expected rebuild-demo-cue/v1 and integer fps=24")
    total = cue["frame_count"]
    rows = cue["keys"]
    if type(total) is not int or not 3 <= total <= 240 or not isinstance(rows, list) or not 3 <= len(rows) <= total:
        raise ValueError("expected 3–240 frames and at least 3 keys")
    prior = -1
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("each key is [frame, shift_m, wave_degrees]")
        t, x, a = row
        if type(t) is not int or not prior < t < total:
            raise ValueError("frame numbers must be strictly increasing")
        if any(type(v) not in (int, float) or not -bound <= v <= bound
               for v, bound in ((x, .4), (a, 100))):
            raise ValueError("shift_m must be within ±0.4 and wave_degrees within ±100")
        prior = t
    if rows[0] != [0, 0, 0] or rows[-1] != [total-1, 0, 0]:
        raise ValueError("start and end must be neutral")
    middle = total // 2
    left, right = next((l, r) for l, r in zip(rows, rows[1:]) if l[0] <= middle <= r[0])
    w = (middle - left[0]) / (right[0] - left[0])
    mid = [l + w * (r - l) for l, r in zip(left[1:], right[1:])]
    if max(abs(mid[0]), abs(math.radians(mid[1]))) < 1e-4:
        raise ValueError("midpoint must be visibly non-neutral")
    return cue, hashlib.sha256(data).hexdigest()

def run_blender(executable, scene, script_args, log, threads):
    cmd = [executable, "-b", "--factory-startup", "--disable-autoexec", "-t", str(threads)]
    if scene:
        cmd.append(str(scene))
    cmd += ["--python-exit-code", "5", "--python", str(ROOT/"scene.py"), "--", *script_args]
    with log.open("wb") as stream:
        proc = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, timeout=240)
    if proc.returncode:
        raise ValueError(f"Blender exited {proc.returncode}; see {log}")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cue", type=Path, default=ROOT/"examples/wave.json")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--blender", default="blender")
    p.add_argument("--threads", type=int, choices=range(1, 9), default=2)
    args = p.parse_args()
    cue, digest = load_cue(args.cue)
    blender = shutil.which(args.blender)
    if blender is None:
        raise ValueError("Blender not found; set --blender to its executable")
    version = subprocess.check_output([blender, "--version"], text=True, timeout=15).splitlines()[0]
    if version.split()[:2] != ["Blender", "4.3.2"]:
        raise ValueError(f"this preview requires Blender 4.3.2; found {version}")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("output must be empty; choose a new --output")
    packed = out/"cue-used.json"
    packed.write_text(json.dumps(cue, indent=2) + "\n", encoding="utf-8")
    work = out/"demo.blend"
    run_blender(blender, None, ["build", str(packed), str(work)], out/"build.log", args.threads)
    run_blender(blender, work, ["verify", str(packed), str(out)], out/"reopen.log", args.threads)
    result = json.loads((out/"check.json").read_text(encoding="utf-8"))
    result.update(blender=version, input_sha256=digest)
    (out/"check.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Built and reopened {work}; see preview.png and check.json")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        sys.exit(2)
