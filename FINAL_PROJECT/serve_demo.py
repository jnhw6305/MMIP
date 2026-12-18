"""Local-only replay demo server. No API key or third-party dependencies."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    folder=Path(__file__).resolve().parent/'demo'
    print(f'CreditGuard saved-trace demo: http://127.0.0.1:{a.port}/ (zero API calls)',flush=True)
    ThreadingHTTPServer(('127.0.0.1',a.port),partial(SimpleHTTPRequestHandler,directory=str(folder))).serve_forever()
