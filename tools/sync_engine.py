"""Copy the shared video engine from a local clone of claude-video-marketing-manager into this plugin.

  python tools/sync_engine.py <path to claude-video-marketing-manager clone> [--dry-run]

Copies engine/ and the shared tools (tts, render, beats, mix, capture, contact). tools/ws.py is NOT copied: this
plugin's ws.py looks for the ads workspace. Writes the source commit to ENGINE_VERSION. Review the diff, then commit.
"""
import argparse, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ["tts.py", "render.py", "beats.py", "mix.py", "capture.py", "contact.py"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = pathlib.Path(a.source).resolve()
    if not (src / "engine" / "template.js").exists(): sys.exit(f"{src} does not look like claude-video-marketing-manager")
    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    files = [(p, ROOT / "engine" / p.relative_to(src / "engine")) for p in (src / "engine").rglob("*") if p.is_file()]
    files += [(src / "tools" / t, ROOT / "tools" / t) for t in TOOLS]
    for s, d in files:
        same = d.exists() and d.read_bytes() == s.read_bytes()
        if same: continue
        print(("would copy " if a.dry_run else "copy ") + str(d.relative_to(ROOT)))
        if not a.dry_run:
            d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, d)
    if not a.dry_run:
        (ROOT / "ENGINE_VERSION").write_text(f"{commit}  claude-video-marketing-manager (engine/ and tools/ "
                                             f"{' '.join(t[:-3] for t in TOOLS)}; ws.py is local)\n", encoding="utf-8")
        print(f"ENGINE_VERSION = {commit}. Note: engine/template.html <title> and the tools' docstrings may need the ads wording again.")


if __name__ == "__main__":
    main()
