"""仅监听本机的文档识别与问答服务。"""
import json,threading,time,webbrowser,sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from documents import extract,LIMIT
from models import answer

ROOT=Path(__file__).resolve().parent
HOST="127.0.0.1:8505"
HOME="http://"+HOST
LOCK=threading.Lock()
STATIC={"/":("index.html","text/html; charset=utf-8"),
        "/notice.pdf":("samples/notice.pdf","application/pdf"),
        "/scan.png":("samples/scan.png","image/png"),
        "/astronaut.png":("samples/astronaut.png","image/png")}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,raw,kind):
        self.send_response(200)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host")!=HOST or self.path not in STATIC:
            return self.send_error(404)
        path,kind=STATIC[self.path]
        self.send((ROOT/path).read_bytes(),kind)

    def do_POST(self):
        url=urlsplit(self.path)
        if (self.headers.get("Host")!=HOST or self.headers.get("Origin")!=HOME or
            url.path not in ("/read","/ask")):
            return self.send_error(403)
        length=self.headers.get("Content-Length","")
        if not length.isdigit() or not 0<int(length)<=LIMIT:
            return self.send_error(413)
        start=time.perf_counter()
        try:
            raw=self.rfile.read(int(length))
            if not LOCK.acquire(False):
                raise RuntimeError("另一个任务正在运行，请稍候。")
            try:
                if url.path=="/read":
                    args=parse_qs(url.query)
                    output=extract(raw,args["kind"][0],int(args["page"][0]),args.get("force")==["1"])
                else:
                    output=answer(json.loads(raw))
            finally:
                LOCK.release()
            output["seconds"]=round(time.perf_counter()-start,2)
        except Exception as e:
            label="文件读取失败，请检查格式、密码或文件完整性。" if url.path=="/read" else "本地模型调用失败。"
            output={"error":label+str(e)[:360]}
        self.send(json.dumps(output,ensure_ascii=False).encode(),"application/json")

if __name__=="__main__":
    try:
        with ThreadingHTTPServer(("127.0.0.1",8505),Handler) as server:
            print("本地文档助手已启动",HOME,"  按 Ctrl+C 退出。",flush=True)
            if "--no-browser" not in sys.argv:
                threading.Timer(.5,webbrowser.open,args=[HOME]).start()
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        sys.exit(f"端口 8505 不可用，请检查本项目是否已启动。{exc}")
