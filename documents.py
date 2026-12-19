"""文档识别。所有输入均来自内存，只对当前页执行识别。"""
from io import BytesIO
import base64, math, zipfile
from functools import lru_cache
from defusedxml import ElementTree
from PIL import Image, ImageOps
import pypdfium2 as pdf

LIMIT = 20 * 1024 * 1024

@lru_cache(maxsize=1)
def engine():
    from rapidocr import RapidOCR
    return RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads":4,
                            "EngineConfig.onnxruntime.inter_op_num_threads":1})

def ocr(image):
    result = engine()(image)
    return "\n".join(result.txts or ())

def picture(raw):
    with Image.open(BytesIO(raw),formats=["JPEG","PNG","WEBP"]) as img:
        if img.width*img.height>32_000_000:
            raise ValueError("图片超过 3200 万像素，请先缩小。")
        img=ImageOps.exif_transpose(img)
        img.thumbnail((2200,2200))
        if "A" in img.getbands() or "transparency" in img.info:
            rgba=img.convert("RGBA")
            bg=Image.new("RGB",img.size,"white")
            bg.paste(rgba,mask=rgba.getchannel("A"))
            return bg
        return img.convert("RGB")

def jpeg(image):
    copy=image.copy()
    copy.thumbnail((1560,1560))
    out=BytesIO()
    copy.save(out,"JPEG",quality=91)
    return base64.b64encode(out.getvalue()).decode("ascii")

def docx_text(raw):
    w="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(BytesIO(raw)) as z:
        info=z.getinfo("word/document.xml")
        if info.file_size>12_000_000:
            raise ValueError("文档正文过长，请分段另存。")
        root=ElementTree.fromstring(z.read(info),forbid_dtd=True)
    lines=[]
    for p in root.iter(w+"p"):
        line="".join(t.text or "" for t in p.iter(w+"t")).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)

def pdf_page(data,index):
    doc=pdf.PdfDocument(data)
    try:
        count=len(doc)
        if not 1<=index<=count:
            raise ValueError("PDF 页码超出范围。")
        page=doc[index-1]
        width,height=page.get_size()
        if not (0<min(width,height) and math.isfinite(width+height)):
            raise ValueError("PDF 页面尺寸无效。")
        textpage=page.get_textpage()
        try:
            text=textpage.get_text_bounded().replace("\r","").strip()
        finally:
            textpage.close()
        bitmap=page.render(scale=min(3,2100/max(width,height)))
        try:
            image=bitmap.to_pil().convert("RGB").copy()
        finally:
            bitmap.close()
        return count,text,image
    finally:
        doc.close()

def extract(raw,kind,index=1,force=False):
    if not raw or len(raw)>LIMIT:
        raise ValueError("请选择不超过 20 MB 的非空文件。")
    image=None
    text=""
    pages=1
    if kind=="pdf":
        pages,text,image=pdf_page(raw,index)
        method="PDF 文字层"
    elif kind=="docx":
        text=docx_text(raw)
        method="Word 正文"
    elif kind=="txt":
        if len(raw)>2_000_000:
            raise ValueError("TXT 最多 2 MB。")
        try:
            text=raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text=raw.decode("gb18030")
        method="纯文本"
    elif kind in ("jpg","jpeg","png","webp"):
        image=picture(raw)
        method="图片"
    else:
        raise ValueError("请上传 PDF、DOCX、TXT、JPG、PNG 或 WEBP。")
    note=""
    if image is not None and (not text or force):
        try:
            text=ocr(image)
            method="RapidOCR"
        except Exception as exc:
            note="OCR 未完成，可使用图像理解。"+str(exc)[:180]
        if not note and not text:
            note="没有检测到清晰文字。可切换到图像理解。"
    elif not text:
        note="没有读取到正文。若是嵌入图片的 Word 文档，请另存为 PDF 后识别。"
    if len(text)>500000:
        raise ValueError("正文超过 50 万字符，请分段另存。")
    return dict(method=method,pages=pages,text=text,note=note,image=jpeg(image) if image else "")
