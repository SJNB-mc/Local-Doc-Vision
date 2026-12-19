"""本机自测，不用 Ollama 也能检查 PDF 和真实 OCR。"""
from pathlib import Path
from documents import extract
import sys
from models import answer
samples=Path(__file__).resolve().parent/"samples"
def compact(item):
    return "".join(item["text"].split())
def main():
    raw=(samples/"notice.pdf").read_bytes()
    first=extract(raw,"pdf",1)
    second=extract(raw,"pdf",2)
    scan=extract((samples/"scan.png").read_bytes(),"png")
    for item in (first,second,scan):
        print(item["method"],"\n",item["text"],item["note"])
    assert first["pages"]==2 and "14:00" in compact(first) and "教学楼302" in compact(first)
    for item in (second,scan):
        assert item["method"]=="RapidOCR" and "09:30" in compact(item) and "图书馆205" in compact(item)
    print("通过：PDF 文字层、PDF 扫描页、独立 PNG 的时间和地点均与样例相符。")
    if "--models" in sys.argv:
        photo=extract((samples/"astronaut.png").read_bytes(),"png")
        for task in (dict(mode="text",text=second["text"],question="活动时间和地点是什么？"),
                     dict(mode="vision",image=photo["image"],question="图中人物穿的衣服主要是什么颜色？")):
            reply=answer(task)
            if "missing" in reply:
                raise RuntimeError("请先在网页中安装模型 "+reply["missing"])
            print(reply["model"],"CPU",reply["answer"])
        print("两个模型均已返回回答。请人工核对内容，第二页为 09:30、图书馆 205 室，照片中衣服为橙色。")
if __name__=="__main__":
    main()
