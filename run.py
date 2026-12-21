"""Cross-platform entry point for the local app and the noninteractive demo."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
CHECK = "import rapidocr,onnxruntime,pypdfium2,PIL,defusedxml"


def execute(*args):
    return subprocess.run([str(PYTHON), "-X", "utf8", *args], cwd=ROOT).returncode


def setup():
    if not PYTHON.exists():
        print("正在项目目录建立 .venv …", flush=True)
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
    marker = VENV / "doc_setup.ok"
    spec = (ROOT / "requirements.txt").read_bytes()
    if not marker.exists() or marker.read_bytes() != spec:
        print("正在安装 PDF 和 OCR 依赖，首次需要联网。", flush=True)
        if execute("-m","pip","install","--disable-pip-version-check","-r","requirements.txt"):
            sys.exit("安装失败。请检查网络和 Python 版本。云端请在环境设置脚本中运行 python3 run.py setup。")
        if execute("-c", CHECK):
            sys.exit("依赖导入失败，请查看上方缺失组件。")
        marker.write_bytes(spec)


def main():
    parser = argparse.ArgumentParser(description="阅页 · 本地文档助手")
    parser.add_argument("action", nargs="?", default="demo", choices=("setup","demo","serve"))
    parser.add_argument("--models",action="store_true",help="运行本机两个 Ollama 模型测试")
    parser.add_argument("--no-browser",action="store_true",help="启动网页时不打开浏览器")
    args = parser.parse_args()
    if args.models and args.action != "demo":
        parser.error("--models 仅适用于 demo")
    if sys.version_info < (3,10):
        sys.exit("需要 Python 3.10 或更高版本，建议使用 3.12。")
    setup()
    if args.action == "setup":
        print("依赖已就绪。")
        return 0
    if args.action == "serve":
        return execute("app.py", *(["--no-browser"] if args.no_browser else []))
    return execute("demo.py", *(["--models"] if args.models else []))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
