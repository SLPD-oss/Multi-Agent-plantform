"""生成桌面 ZIP。Windows 自动安装验收，Mac 仅封装签名，交由用户实机测试。"""

import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
OUTPUT = ROOT / "release"


def verify(exe: Path, temp: Path):
    """在临时数据目录中打开原生窗口，使用测试版报告文件传回阶段。"""
    report = temp / "check.json"
    try:
        proc = subprocess.run(
            [str(exe), "--smoke-test"],
            cwd=temp,
            env=dict(os.environ, AGENT_LAB_CHECK=str(report)),
            timeout=150,
            check=False,
        )
        if (
            proc.returncode
            or not report.exists()
            or json.loads(report.read_text(encoding="utf-8"))
            != ["members", "assets", "board", "meeting", "step", "export"]
        ):
            raise RuntimeError("安装后的桌面程序验收未通过")
    finally:
        # GitHub 的摘要只包含阶段名或异常类别，不包含实验数据和用户目录。
        if report.exists():
            result = report.read_text(encoding="utf-8")
            print("Window check", result)
            if "export" not in result:
                print("::error::Window check stopped at " + result[:300])
        else:
            print("::error::Native window did not return a check file")
    print("PASS native desktop, six members, assets, board, meeting, round four, ZIP with 24 records")


def windows(temp: Path):
    compiler = shutil.which("iscc") or str(
        Path(os.environ["ProgramFiles(x86)"]) / "Inno Setup 6" / "ISCC.exe"
    )
    subprocess.run(
        [compiler, "/Q", f"/DLabVersion={VERSION}", str(ROOT / "desktop/setup.iss")], check=True
    )
    installer = "AgentLab-Setup-x64.exe"
    package = OUTPUT / f"AgentLab-{VERSION}-Windows-x64.zip"
    with ZipFile(package, "w", ZIP_STORED) as z:
        z.write(ROOT / "build" / installer, installer)
        z.write(ROOT / "desktop/windows.txt", "安装说明.txt")
        z.write(ROOT / "LICENSE", "LICENSE.txt")
    with ZipFile(package) as z:
        z.extractall(temp)
    # 实际安装到独立测试目录。禁止自动启动，避免污染验收数据和测试机桌面。
    location = temp / "Agent Lab"
    quiet = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    subprocess.run(
        [str(temp / installer), *quiet, f"/DIR={location}", "/TASKS=", "/NOICONS"],
        check=True,
        timeout=180,
    )
    verify(location / "Agent Lab.exe", temp)
    subprocess.run([str(location / "unins000.exe"), *quiet], check=True, timeout=120)
    if (location / "Agent Lab.exe").exists():
        raise RuntimeError("验证卸载失败")


def macos(temp: Path):
    if platform.machine() != "arm64":
        raise RuntimeError("此版本要求 Apple Silicon 运行器")
    package = OUTPUT / f"AgentLab-{VERSION}-macOS-arm64.zip"
    app = ROOT / "dist/Agent Lab.app"
    plist = app / "Contents/Info.plist"
    meta = plistlib.loads(plist.read_bytes())
    meta.update(
        CFBundleShortVersionString=VERSION,
        CFBundleVersion=VERSION,
        NSHighResolutionCapable=True,
        NSAppTransportSecurity={"NSAllowsLocalNetworking": True},
    )
    plist.write_bytes(plistlib.dumps(meta))
    # 修改清单后重新做 ad hoc 签名，供 Apple Silicon 校验本地二进制。没有开发者证书。
    subprocess.run(["codesign", "--force", "--sign", "-", "--timestamp=none", str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    staging = temp / "archive"
    staging.mkdir()
    shutil.copy2(ROOT / "desktop/macos.txt", staging / "安装说明.txt")
    shutil.copy2(ROOT / "LICENSE", staging / "LICENSE.txt")
    # ditto 保留应用内部的权限与符号链接。用相同工具解压产物并验证签名。
    subprocess.run(["ditto", str(app), str(staging / app.name)], check=True)
    subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", str(staging), str(package)], check=True)
    subprocess.run(["ditto", "-x", "-k", str(package), str(temp)], check=True)
    restored = temp / app.name
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(restored)], check=True)
    # 只检查交付包的签名和解压完整性，不在 Mac 运行器启动产品或执行实验。
    print("Packaged Apple Silicon ZIP for manual testing")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="Agent Lab ") as tmp:
        if sys.platform == "win32":
            windows(Path(tmp))
        elif sys.platform == "darwin":
            macos(Path(tmp))
        else:
            raise SystemExit("请在 Windows x64 或 Apple Silicon 主机上制作对应压缩包")
