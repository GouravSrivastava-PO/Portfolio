"""Builds dist/lambda.zip for the python3.12 x86_64 Lambda runtime.

Works on macOS, Linux and Windows: it only downloads prebuilt manylinux wheels and unpacks the
vendored pyswisseph wheel (built for Linux x86_64 / glibc 2.29, see docs/admin-guide.md).
boto3 is not bundled: the Lambda runtime provides it.

Usage: python scripts/build_lambda.py
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "dist", "lambda.zip")
FRONTEND = ["index.html", "app.js", "app.css", "favicon.svg", "cities.json.gz"]
FIXED_TIME = (2020, 1, 1, 0, 0, 0)  # reproducible zips -> stable source_code_hash


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        deps = os.path.join(tmp, "deps")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--no-compile",
                        "--target", deps, "--platform", "manylinux2014_x86_64",
                        "--implementation", "cp", "--python-version", "3.12", "--only-binary=:all:",
                        "-r", os.path.join(ROOT, "requirements.txt")], check=True)
        for whl in glob.glob(os.path.join(ROOT, "vendor", "*.whl")):
            with zipfile.ZipFile(whl) as z:
                z.extractall(deps)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        if os.path.exists(OUT):
            os.remove(OUT)
        files: list[tuple[str, str]] = []
        for base, _, names in os.walk(deps):
            for n in names:
                full = os.path.join(base, n)
                rel = os.path.relpath(full, deps)
                if "__pycache__" in rel or rel.endswith(".pyc"):
                    continue
                files.append((full, rel))
        src = os.path.join(ROOT, "src")
        for base, _, names in os.walk(os.path.join(src, "cosmic")):
            for n in names:
                if n.endswith((".py", ".yaml", ".se1")):
                    full = os.path.join(base, n)
                    files.append((full, os.path.relpath(full, src)))
        for n in FRONTEND:
            files.append((os.path.join(ROOT, "frontend", n), f"frontend/{n}"))
        lic = os.path.join(tmp, "LICENSE.txt")
        with open(lic, "w", encoding="utf-8") as fh:
            fh.write("Cosmic Consensus is free software under the GNU Affero General Public License v3.\n"
                     "It uses the Swiss Ephemeris (Astrodienst AG) under the AGPL.\n"
                     "Source code: https://github.com/GouravSrivastava-PO/portfolio/tree/main/cosmic-consensus\n\n")
            fh.write(open(os.path.join(ROOT, "LICENSE"), encoding="utf-8").read())
        files.append((lic, "frontend/LICENSE.txt"))
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for full, rel in sorted(files, key=lambda x: x[1]):
                info = zipfile.ZipInfo(rel.replace(os.sep, "/"), FIXED_TIME)
                info.external_attr = 0o644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with open(full, "rb") as fh:
                    z.writestr(info, fh.read())
    print(f"{OUT}: {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
