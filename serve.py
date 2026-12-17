from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from sync import refresh,ROOT
import time,os

def loop():
    while True:
        try: refresh()
        except Exception as e: print('Sync error:',e,flush=True)
        time.sleep(3600)

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('PORT','8765'))),partial(SimpleHTTPRequestHandler,directory=str(ROOT/'site')))
    Thread(target=loop,daemon=True).start()
    print('Open http://127.0.0.1:'+str(server.server_port),flush=True)
    server.serve_forever()
