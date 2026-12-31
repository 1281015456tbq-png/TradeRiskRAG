from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import urllib.parse as url,shutil,webbrowser,sys
from rag import *
root=Path(__file__).parent
import os
os.chdir(root)
engine=Engine()
meta=dict(companies=sources,questions=read('questions.json'),count=len(engine.docs))
class Handler(BaseHTTPRequestHandler):
    def send(self,b,mime='application/json',status=200):
        if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        path=url.urlsplit(self.path).path
        if path=='/':return self.send(Path('index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/meta':return self.send(meta)
        if path=='/tests' and Path('evaluation/run.json').exists():return self.send(Path('evaluation/run.json').read_bytes())
        if path in ['/reports/'+s['code']+'.pdf' for s in sources] and Path(path[1:]).exists():
            return self.send(Path(path[1:]).read_bytes(),'application/pdf')
        self.send_error(404)
    def do_POST(self):
        if self.path!='/ask' or self.headers.get_content_type()!='application/json':return self.send_error(400)
        try:
            d=json.loads(self.rfile.read(min(8192,int(self.headers['Content-Length']))))
            self.send(engine.ask(d['q'],d.get('scope')))
        except (KeyError,ValueError,TypeError) as e:self.send(dict(error=str(e)),status=400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8766),Handler)
    print('http://127.0.0.1:8766',flush=True)
    if '--quiet' not in sys.argv:webbrowser.open('http://127.0.0.1:8766')
    server.serve_forever()


