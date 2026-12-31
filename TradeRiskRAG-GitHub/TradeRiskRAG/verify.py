"""Smoke-test the local website with its recorded ten questions."""
from indexer import *
import urllib.request as u
from urllib.error import HTTPError
import hashlib
base='http://127.0.0.1:8766'
def ask(q,scope):
    b=json.dumps(dict(q=q,scope=scope)).encode()
    return json.load(u.urlopen(u.Request(base+'/ask',b,headers={'Content-Type':'application/json'})))
meta=json.load(u.urlopen(base+'/meta'))
assert len(meta['companies'])==12
for m in sources:
    b=u.urlopen(base+'/reports/'+m['code']+'.pdf').read()
    assert hashlib.sha256(b).hexdigest()==m['sha256']
print('Verified 12 reports')
for i,r in enumerate(read('evaluation/run.json'),1):
    rows=ask(r['q'],[])
    print(i,rows==r['rows'],sum(len(a['hits']) for a in rows))
    assert rows==r['rows']
    for a in rows:
        for h in a['hits']:
            assert 1<=h['page']<=next(m['pages'] for m in sources if m['name']==a['name'])
assert len(ask('有哪些海外生产基地？',['格力电器','比亚迪']))==2
try:ask('比亚迪的营业收入是多少',['美的集团'])
except HTTPError as e:assert e.code==400
else:raise AssertionError
print('Scope OK')
