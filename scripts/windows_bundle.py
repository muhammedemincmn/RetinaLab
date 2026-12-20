"""Create a lightweight Windows release from the tracked files of HEAD."""

import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "output" / "RetinaLab-Windows-x64.zip"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build():
    files = (
        git(
            "ls-tree",
            "-r",
            "--name-only",
            "HEAD",
            "--",
            "RetinaLab.bat",
            ".streamlit/config.toml",
            ".python-version",
            "app.py",
            "pyproject.toml",
            "uv.lock",
            "README.md",
            "LICENSE",
            "src",
            "configs",
            "docs",
            "data/README.md",
        )
        .decode()
        .splitlines()
    )
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DEST, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            if (
                Path(name).suffix
                not in {
                    ".bat",
                    ".toml",
                    ".py",
                    ".md",
                    ".lock",
                    ".json",
                    ".csv",
                    ".css",
                    ".html",
                    ".png",
                }
                and name not in {".python-version", "LICENSE"}
            ):
                raise ValueError(name)
            if name.endswith(".png") and name != "docs/assets/retinalab.png":
                raise ValueError(name)
            content = git("show", f"HEAD:{name}")
            if name.endswith(".bat"):
                content = content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            archive.writestr("RetinaLab/" + name, content)
    print(DEST)


if __name__ == "__main__":
    build()
