"""Loopback-only local HTTP interface. Run: python -m src.api --port 8000."""
import argparse
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from .application import Application,BusyError


def handler_for(application):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,data):
            body=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(body)
        def do_GET(self):
            try:
                url=urlparse(self.path);query=parse_qs(url.query,keep_blank_values=True)
                if any(len(v)!=1 for v in query.values()):raise ValueError('Repeated query parameter')
                data={k:v[0] for k,v in query.items()}
                if url.path=='/health':return self.reply(200,{'status':'ok'})
                if url.path=='/catalog':
                    if set(data)-{'collection'}:raise ValueError('Unknown request fields')
                    return self.reply(200,application.catalog(data.get('collection','fresh')))
                if url.path in ('/article','/history'):return self.reply(200,application.graph(url.path[1:],data))
                return self.reply(404,{'message':'Not found'})
            except ValueError:return self.reply(400,{'message':'Invalid provision, collection or date.'})
            except Exception:return self.reply(503,{'message':'Reviewed sources are unavailable. Check the local setup.'})
        def do_POST(self):
            if self.path!='/answer':return self.reply(404,{'message':'Not found'})
            origin=self.headers.get('Origin')
            if origin and origin not in ('http://localhost:3000','http://127.0.0.1:3000'):
                return self.reply(403,{'message':'Origin not allowed'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'message':'JSON required'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=16384:return self.reply(413,{'message':'Request exceeds size limit'})
                data=json.loads(self.rfile.read(size))
                return self.reply(200,application.answer(data))
            except (ValueError,UnicodeDecodeError):return self.reply(400,{'message':'Enter a question, valid collection and YYYY-MM-DD date.'})
            except BusyError:return self.reply(429,{'message':'Another answer is running. Please wait and retry.'})
            except Exception:return self.reply(503,{'message':'Answer service unavailable. Check the local database and model configuration.'})
    return Handler


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8000);args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),handler_for(Application()))
    print(f'LexGraph local API: http://127.0.0.1:{args.port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
