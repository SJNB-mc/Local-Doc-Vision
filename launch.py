"""首次运行用项目自己的虚拟环境安装依赖。"""
import os, sys, subprocess
from pathlib import Path
if sys.prefix==sys.base_prefix:
    sys.exit("请双击 start.bat 启动。")
os.chdir(Path(__file__).resolve().parent)
marker=Path(sys.prefix)/"doc_setup.ok"
spec=Path("requirements.txt").read_bytes()
if not marker.exists() or marker.read_bytes()!=spec:
    print("正在安装本地 OCR 和文档处理组件，首次需要联网，请等待。",flush=True)
    subprocess.check_call([sys.executable,"-m","pip","install","--disable-pip-version-check","-r","requirements.txt"])
    subprocess.check_call([sys.executable,"-c","import rapidocr,onnxruntime,pypdfium2,PIL,defusedxml"])
    marker.write_bytes(spec)
import runpy
runpy.run_path("app.py",run_name="__main__")
