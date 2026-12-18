"""List callable model names without printing credentials."""
import json
import os
import urllib.request

key=os.environ.get('GEMINI_API_KEY')
if not key:
    raise SystemExit('GEMINI_API_KEY missing in this process')
req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models',headers={'x-goog-api-key':key})
try:
    with urllib.request.urlopen(req,timeout=25) as response:
        data=json.load(response)
    print(json.dumps([m['name'] for m in data.get('models',[]) if 'generateContent' in m.get('supportedGenerationMethods',[])],indent=2))
except Exception as exc:
    print(type(exc).__name__,getattr(exc,'code','connection error'))
    raise SystemExit(1)
