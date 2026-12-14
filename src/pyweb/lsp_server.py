"""Bounded JSON-RPC stdio transport for the static route language service."""
import argparse
import json
import sys
from pathlib import Path
from .lsp_routes import RouteLanguageService

MAX_FRAME=1048576

def read_message(stream):
    headers={}
    for _ in range(16):
        raw=stream.readline(1025)
        if not raw:
            if not headers:return None
            raise ValueError("Truncated LSP headers")
        if len(raw)>1024:raise ValueError("Header too long")
        if raw==b"\r\n":break
        key,sep,value=raw.decode("ascii").strip().partition(":")
        key=key.lower()
        if not sep or key in headers:raise ValueError("Invalid LSP header")
        headers[key]=value.strip()
    else:raise ValueError("Too many headers")
    length=headers.get("content-length","")
    if not length.isascii() or not length.isdecimal() or len(length)>7 or not 1<=int(length)<=MAX_FRAME:
        raise ValueError("Invalid frame length")
    payload=stream.read(int(length))
    if len(payload)!=int(length):raise ValueError("Truncated frame")
    return json.loads(payload)

def send(stream,message):
    payload=json.dumps(message,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
    if len(payload)>MAX_FRAME:raise ValueError("Output limit exceeded")
    stream.write(f"Content-Length: {len(payload)}\r\n\r\n".encode()+payload)
    stream.flush()

class Server:
    def __init__(self,root,output):
        self.service=RouteLanguageService(root);self.output=output
        self.initialized=False;self.shutdown=False;self.stopped=False

    def notify(self,method,params):
        send(self.output,{"jsonrpc":"2.0","method":method,"params":params})

    def dispatch(self,message):
        if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or not isinstance(message.get("method"),str):
            send(self.output,{"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request"}})
            return
        has_id="id" in message
        identity=message.get("id")
        if has_id and type(identity) not in (str,int,type(None)):
            send(self.output,{"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request ID"}})
            return
        def reply(result=None,error=None):
            if not has_id:return
            out={"jsonrpc":"2.0","id":identity}
            out["error" if error else "result"]=error if error else result
            send(self.output,out)
        method=message["method"];params=message.get("params",{})
        try:
            if method=="exit":
                self.stopped=True;return
            if method=="initialize" and not self.initialized and not self.shutdown:
                self.initialized=True
                reply({"capabilities":{"textDocumentSync":{"openClose":True,"change":1},
                    "completionProvider":{"triggerCharacters":["/"]}},"serverInfo":{"name":"mss-pyweb-routes"}})
                return
            if not self.initialized or self.shutdown:
                reply(error={"code":-32002,"message":"Server unavailable"});return
            if method=="shutdown":
                self.shutdown=True;reply();return
            if method=="initialized" or method=="$/cancelRequest":return
            if method in ("textDocument/didOpen","textDocument/didChange","textDocument/didClose"):
                uri=params["textDocument"]["uri"]
                if method=="textDocument/didClose":
                    self.service.close(uri);diagnostics=[]
                elif method=="textDocument/didOpen":
                    diagnostics=self.service.open(uri,params["textDocument"]["text"])
                else:
                    changes=params["contentChanges"]
                    if not isinstance(changes,list) or len(changes)!=1 or set(changes[0])!={"text"}:
                        raise ValueError("Full text sync required")
                    diagnostics=self.service.open(uri,changes[0]["text"])
                self.notify("textDocument/publishDiagnostics",{"uri":uri,"diagnostics":diagnostics})
                reply();return
            if method=="textDocument/completion":
                self.service._path(params["textDocument"]["uri"])
                reply({"isIncomplete":False,"items":self.service.completion()});return
            reply(error={"code":-32601,"message":"Method not found"})
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
            reply(error={"code":-32602,"message":"Invalid parameters"})

def serve(root,input_stream,output_stream):
    server=Server(root,output_stream)
    while not server.stopped:
        message=read_message(input_stream)
        if message is None:break
        server.dispatch(message)
    return 0 if server.shutdown else 1

def main():
    parser=argparse.ArgumentParser(description="PyWeb route language server")
    parser.add_argument("--root",type=Path,default=Path.cwd())
    args=parser.parse_args()
    try:return serve(args.root,sys.stdin.buffer,sys.stdout.buffer)
    except (ValueError,UnicodeError,RecursionError):
        print("Invalid language server stream",file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
