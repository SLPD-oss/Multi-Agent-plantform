"""按当前操作系统构建独立应用。两种桌面系统共用内核与资源清单。"""

import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
NAME = "Agent Lab"


def icon():
    # 按本项目 mark.svg 的网格直接绘制应用徽标，生成 Windows 和 macOS 的多分辨率图标。
    canvas = Image.new("RGBA", (1024, 1024))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((54, 54, 970, 970), radius=200, fill="#171d2a")
    draw.rounded_rectangle((70, 70, 954, 954), radius=188, outline="#354153", width=8)
    for points in [
        [
            (14, 1),
            (22, 1),
            (22, 5),
            (27, 5),
            (27, 11),
            (21, 11),
            (21, 10),
            (15, 10),
            (15, 11),
            (9, 11),
            (9, 5),
            (14, 5),
        ],
        [(6, 13), (14, 13), (14, 21), (6, 21)],
        [(22, 13), (30, 13), (30, 21), (22, 21)],
        [(2, 23), (18, 23), (18, 34), (2, 34)],
        [(20, 23), (34, 23), (34, 34), (20, 34)],
    ]:
        draw.polygon([(170 + x * 19, 170 + y * 19) for x, y in points], fill="#87eed5")
    for x in (6, 24):
        draw.rectangle(
            (170 + x * 19, 170 + 29 * 19, 170 + (14 if x == 6 else 30) * 19, 170 + 34 * 19),
            fill="#2d9f8f",
        )
    canvas.save(BUILD / "lab.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    canvas.save(BUILD / "lab.icns")


def licenses():
    """随二进制提供依赖版本及发行包中的许可文本，另保留办公室原始许可。"""
    records = []
    # 手臂和坐姿逻辑是前端源码，Python 包清单不会自动发现它们的许可。
    for source in sorted((ROOT / "app/web/licenses").glob("*.txt")):
        records.extend([f"==== {source.stem} ====\n", source.read_text(encoding="utf-8")])
    for dist in sorted(metadata.distributions(), key=lambda item: item.name.lower()):
        records.append(f"\n==== {dist.name} {dist.version} ====\n")
        for path in dist.files or []:
            if path.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")) and path.suffix != ".py":
                text = Path(dist.locate_file(path))
                if text.is_file() and text.suffix.lower() in {"", ".txt", ".md", ".rst", ".html"}:
                    records.append(text.read_text(encoding="utf-8", errors="replace"))
    python_license = Path(os.__file__).parent / "LICENSE.txt"
    if python_license.exists():
        records.append(python_license.read_text(encoding="utf-8"))
    (BUILD / "THIRD-PARTY.txt").write_text("\n".join(records), encoding="utf-8")


def main():
    BUILD.mkdir(exist_ok=True)
    icon()
    licenses()
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--noupx",
        "--name",
        NAME,
        "--paths",
        str(ROOT),
        "--specpath",
        str(BUILD),
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(BUILD / "temp"),
        "--add-data",
        f"{ROOT / 'app' / 'web'}:app/web",
        "--add-data",
        f"{ROOT / 'LICENSE'}:.",
        "--add-data",
        f"{BUILD / 'THIRD-PARTY.txt'}:.",
        # HTTPS 根证书和系统凭据库只用于用户主动开启的 DeepSeek 实验。
        "--collect-data",
        "certifi",
        "--recursive-copy-metadata",
        "keyring",
        "--collect-data",
        "nicegui",
        "--recursive-copy-metadata",
        "nicegui",
        "--copy-metadata",
        "pywebview",
        "--hidden-import",
        "engineio.async_drivers.asgi",
        "--hidden-import",
        "uvicorn.protocols.websockets.websockets_sansio_impl",
        "--exclude-module",
        "playwright",
        "--exclude-module",
        "pytest",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "IPython",
        "--exclude-module",
        "matplotlib",
    ]
    if sys.platform == "win32":
        args += [
            "--windowed",
            "--icon",
            str(BUILD / "lab.ico"),
            "--hidden-import",
            "webview.platforms.edgechromium",
            "--hidden-import",
            "clr",
        ]
    elif sys.platform == "darwin":
        args += [
            "--windowed",
            "--icon",
            str(BUILD / "lab.icns"),
            "--target-arch",
            "arm64",
            "--osx-bundle-identifier",
            "org.slpd.agentlab",
            "--hidden-import",
            "webview.platforms.cocoa",
        ]
    subprocess.run([*args, str(ROOT / "desktop" / "launcher.py")], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
