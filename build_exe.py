from __future__ import annotations

import argparse
import os

import PyInstaller.__main__

NAME = "StudentDropoutDashboard"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--onedir", action="store_true", help="build a folder instead of a single .exe")
    parser.add_argument("--debug", action="store_true", help="keep the console window to see errors")
    args = parser.parse_args()

    sep = os.pathsep
    options = [
        "launcher.py",
        "--name", NAME,
        "--noconfirm",
        "--clean",
        "--onedir" if args.onedir else "--onefile",
        "--paths", "src",
        "--add-data", f"data{sep}data",
        "--add-data", f"assets{sep}assets",

        "--collect-data", "dash",
        "--collect-data", "plotly",
        "--collect-submodules", "dash",
        "--collect-submodules", "plotly",
        "--collect-submodules", "sklearn",
        "--collect-all", "webview",
    ]
    if not args.debug:
        options.append("--windowed")

    PyInstaller.__main__.run(options)


if __name__ == "__main__":
    main()