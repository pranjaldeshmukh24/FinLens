"""Reconcile document fingerprints and look for each reported magnitude on its cited page.
An occurrence does not confirm the row, period, scope, sign or column. Includes OCR.
"""
from pathlib import Path
import json,gzip,re,hashlib
from decimal import Decimal
from collections import Counter,defaultdict
root=Path(__file__).resolve().parents[1]/'data'
catalog={x['slot']:x for x in json.loads((root/'catalog.json').read_text())}
rows=json.loads((root/'financial.json').read_text())
raw=gzip.decompress((root/'chunks.json.gz').read_bytes())
assert hashlib.sha256(raw).hexdigest()==json.loads((root/'coverage.json').read_text())['sha256']
pages=defaultdict(set)
for p in json.loads(raw):
    pages[p['slot'],p['page']].update(Decimal(n.replace(',','')) for n in re.findall(r'(?<![0-9.,])\d+(?:,\d{2,3})*(?:\.\d+)?(?![\d]|\.\d)',p['text']))
second=Path(__file__).with_name('readback.json')
readback=json.loads(second.read_text()) if second.exists() else {}
shots={p.stem for p in (root.parent/'web'/'statements').glob('*.webp')}
images=json.loads(Path(__file__).with_name('image-readings.json').read_text())['records']
counts=Counter()
items=[]
for r in rows:
    slot=r['slot']
    assert catalog[slot]['workbookSha' if r.get('cell') else 'sha256']==r['sha256']
    if r.get('cell'):
        state='cellChecked' if r.get('cellVerified') else 'cellPending'
    else:
        n=abs(Decimal(str(r['value'])))*({'INR million':10,'INR lakh':100,'INR crore':1}[r['sourceUnit']])
        v=pages.get((slot,r['page']))
        state='noPageText' if not v else 'magnitudeFound' if n in v else 'manualCheck'
        text=readback.get(slot+'#'+str(r['page']),'')
        if state=='manualCheck' and n in {Decimal(x.replace(',','')) for x in re.findall(r'(?<![0-9.,])\d+(?:,\d{2,3})*(?:\.\d+)?(?![\d]|\.\d)',text)}: state='secondOCR'
        image=images.get(slot,{}).get(r['metric'])
        if state=='manualCheck' and image is not None and slot+'-'+str(r['page']) in shots and Decimal(str(image))==n:
            state='imageRead'
    items.append(dict(id=r['id'],slot=slot,metric=r['metric'],locator=r.get('cell') or r['page'],state=state,flags=r['flags']))
    counts[state]+=1
output=dict(sourceMatches=len(rows),counts=counts,flagged=sum(bool(r['flags']) for r in rows),details=items)
print({k:v for k,v in output.items() if k!='details'})
Path(__file__).with_name('audit.json').write_text(json.dumps(output,indent=2)+'\n')
mapping={r['id']:r['state'] for r in items}
historical=json.loads((root.parent/'experiments'/'judge-v1.json').read_text())['groups']
data=dict(states=mapping,counts=counts,flagged=output['flagged'],shots=sorted(shots),history={g:t['model_only'] for g,t in historical.items()})
(root.parent/'web'/'verification.mjs').write_text('export default '+json.dumps(data)+'\n')
