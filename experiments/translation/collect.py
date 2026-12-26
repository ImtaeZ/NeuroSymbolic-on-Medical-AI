"""Collect one independent Gemini CLI response per wording in an empty directory."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model", default="gemini-2.5-flash")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    gemini = shutil.which("gemini")
    if not gemini:
        raise SystemExit("Install and authenticate Gemini CLI before collecting a new run.")
    # Invoke the npm entry point directly on Windows to keep multiline study text out of cmd.exe.
    if Path(gemini).suffix.lower() == ".cmd":
        package = Path(gemini).parent / "node_modules/@google/gemini-cli"
        entry = json.loads((package / "package.json").read_text())["bin"]["gemini"]
        cli = [shutil.which("node"), str(package / entry)]
    else:
        cli = [gemini]
    template = (ROOT / "prompt.txt").read_text(encoding="utf-8")
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    for case in cases:
        dest = args.out / (case["id"] + ".json")
        if dest.exists():
            raise SystemExit(f"Refusing to overwrite {dest}")
        prompt = template.replace("{requirement}", case["text"])
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(cli + ["-m", args.model, "-o", "json", "-p", prompt],
                                    cwd=directory, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                                    errors="replace", timeout=180)
        if result.returncode:
            raise SystemExit(result.stderr[-1600:] or "Gemini CLI failed.")
        reply = json.loads(result.stdout)
        if "error" in reply or not reply.get("response"):
            raise SystemExit(str(reply.get("error", "Missing model response.")))
        stats = reply.get("stats", {})
        if stats.get("tools", {}).get("totalCalls", 0):
            raise SystemExit("A tool was called during translation.")
        record = {"requested_model": args.model, "reported_models": list(stats.get("models", {})),
                  "prompt": prompt, "response": reply["response"]}
        dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(case["id"], "saved", flush=True)


if __name__ == "__main__":
    main()
