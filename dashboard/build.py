"""Rebuild the portable dashboard from the archived data with the Python standard library."""
from base64 import b64encode
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from analysis.metrics import tables, calculate

def render():
    template = (HERE/'template.html').read_text(encoding='utf8')
    payload = json.dumps({**tables(), **calculate()}, default=float, ensure_ascii=False)
    for weight in ['400Regular','700Bold']:
        raw=(HERE / 'fonts' / ('DMSans_'+weight+'.woff')).read_bytes()
        template=template.replace('@@'+weight+'@@',b64encode(raw).decode())
    return (template.replace('@@DATA@@',payload.replace('<',r'\u003c'))
                    .replace('@@LICENSE@@',(HERE/'fonts'/'OFL.txt').read_text(encoding='utf8')))

if __name__=='__main__':
    (HERE.parent/'docs'/'index.html').write_text(render(),encoding='utf8')
