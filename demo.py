"""无界面演示，调用原程序的识别/问答代码并生成离线核对报告。"""
from html import escape
from pathlib import Path
import json
import sys
import time
from documents import extract, picture, jpeg
from models import answer, MODELS

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"
OUT = ROOT / "output"
CASES = [
    ("通知 PDF · 第 1 页", "notice.pdf", 1, "PDF 文字层", ("14:00", "教学楼302")),
    ("通知 PDF · 第 2 页", "notice.pdf", 2, "RapidOCR", ("09:30", "图书馆205")),
    ("独立扫描图片", "scan.png", 1, "RapidOCR", ("09:30", "图书馆205")),
]


def render(rows, outputs):
    head = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>阅页 · 识别测试</title>
<style>
body{max-width:960px;margin:36px auto;padding:0 20px;font:16px/1.75 system-ui,sans-serif;color:#173b37;background:#f3f7f6}
h1,h2,h3,p{margin:6px 0}h1{font-size:28px}h2{font-size:20px;margin-top:24px}
section,article{background:white;border:1px solid #dae6e2;border-radius:15px;margin:14px 0;padding:20px;break-inside:avoid}
section{display:grid;grid-template-columns:40% 1fr;gap:24px}img{width:100%;border:1px solid #e4e9e9}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}
small{color:#58746e}b{color:#12654c}strong{color:#a5421e}article img{width:160px}
@media(max-width:650px){section{display:block}}
</style>"""
    n = sum(r["passed"] for r in rows)
    parts = [head, "<h1>阅页 · 本地文档识别测试</h1>",
             f"<p>已通过 {n} / {len(rows)} 项核对。每项检查识别方式、时间和地点，整段文字请对照原图核实。</p>"]
    for r in rows:
        verdict = "<b>通过</b>" if r["passed"] else "<strong>请复核</strong>"
        img = '<img alt="原件" src="data:image/jpeg;base64,' + r["image"] + '">' if r["image"] else ""
        parts.append(f'<section><div>{img}</div><div><h3>{escape(r["name"])}　{verdict}</h3>'
                     f'<small>{escape(r["method"])} · {r["seconds"]} 秒</small>'
                     f'<pre>{escape(r["text"])}</pre><small>{escape(r["note"])}</small></div></section>')
    parts.append("<h2>模型问答</h2>")
    for item in outputs:
        parts.append("<article><h3>"+escape(item["model"])+"</h3>")
        if item.get("image"):
            parts.append('<img alt="问答样图" src="data:image/jpeg;base64,' + item["image"] + '">')
        parts.append("<p>"+escape(item["question"])+"</p><pre>"+escape(item["result"])+"</pre></article>")
    if not outputs:
        parts.append("<p>本次仅测试 PDF 和 OCR，未调用千问或 LLaVA。安装模型后运行 <code>python run.py demo --models</code> 可测试问答。</p>")
    return "".join(parts)+"</html>"


def main():
    rows, outputs = [], []
    for name, filename, page, method, terms in CASES:
        start = time.perf_counter()
        try:
            data = extract((SAMPLES/filename).read_bytes(), filename.split(".")[-1], page)
        except Exception as exc:
            data = dict(method="读取失败",text="",note=str(exc),image="")
        compact = "".join(data["text"].split())
        passed = data["method"] == method and all(t in compact for t in terms)
        row = dict(data,name=name,passed=passed,seconds=round(time.perf_counter()-start,2))
        rows.append(row)
        print(name, "通过" if passed else "失败", data["method"], data["note"], flush=True)
        print(data["text"],flush=True)
    if "--models" in sys.argv:
        for mode,question in [("text","活动时间和地点是什么？"),("vision","人物的衣服主要是什么颜色？")]:
            item = dict(model=MODELS[mode],question=question,answered=False)
            try:
                if mode=="text":
                    task=dict(mode=mode,question=question,text=rows[1]["text"])
                else:
                    item["image"]=jpeg(picture((SAMPLES/"astronaut.png").read_bytes()))
                    task=dict(mode=mode,question=question,image=item["image"])
                reply = answer(task)
                if "missing" in reply:
                    item["result"]="未运行，请先在网页中下载 "+reply["missing"]
                else:
                    item.update(answered=True,result=reply["answer"],port=reply["port"])
            except Exception as exc:
                item["result"]="未完成。"+str(exc)
            outputs.append(item)
            print(item["model"],item["result"],flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT/"report.html").write_text(render(rows,outputs),encoding="utf-8")
    def strip_image(items):
        return [{k:v for k,v in x.items() if k!="image"} for x in items]
    record=dict(documents=strip_image(rows),models=strip_image(outputs))
    (OUT/"results.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf-8")
    print("核对报告",OUT/"report.html")
    if not all(r["passed"] for r in rows):
        return 1
    return 0 if all(i["answered"] for i in outputs) else 2


if __name__=="__main__":
    sys.exit(main())
