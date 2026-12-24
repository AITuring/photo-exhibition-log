"""Offline candidate retrieval. A match is not a confirmed visit."""
import argparse,json,re
from collections import defaultdict
from pathlib import Path
from datetime import date
from exhibits import norm,venue,catalog,dates

def suggest(a):
    samples=defaultdict(list)
    for line in a.ocr.read_text(encoding='utf8').splitlines():
        row=json.loads(line)
        if row:samples[row[0].split('-')[0]].extend(norm(x) for x in row[1:])
    index=defaultdict(list)
    for p in [Path(__file__).resolve().parents[1]/'references'/'catalog.csv',*a.extra]:
        for r in catalog(p):
            m,t=r.get('场馆') or r.get('展厅'),r.get('展名')
            if not m or not t:continue
            name=norm(venue(m))
            if len(name)>=2:index[name[:2]].append((name,False,m,t,r))
            for word in set(map(norm,[t,*re.split('[：:—（(、]',t+'、'+r.get('异名',''))])):
                if len(word)>=4:index[word[:4]].append((word,True,m,t,r))
    data=json.loads((a.folder/'private.json').read_text(encoding='utf8'))
    for k,g in data['segments'].items():
        d=date.fromisoformat(g[0]['time'][:10])
        folder=norm(Path(g[0]['path']).parent.name)
        text='|'.join(samples[k])
        matches={}
        for field,context,n in [(text,'展名片段',4),(text,'馆名',2),(folder,'目录馆名',2)]:
            for prefix in {field[i:i+n] for i in range(len(field)-n+1)}:
                for word,title,m,t,r in index.get(prefix,()):
                    if title!=(n==4) or word not in field:continue
                    key=(m,t,r.get('展讯ID') or '',r.get('展期起') or '',r.get('展期止') or '')
                    if key not in matches:matches[key]=(dates(r,d),set())
                    matches[key][1].add(context)
        def rank(item):
            key,(state,tags)=item
            return ('展名片段' not in tags,'馆名' not in tags,'目录馆名' not in tags,state=='展期冲突',state!='展期内',key)
        best=sorted(matches.items(),key=rank)[:a.limit]
        print(json.dumps({'段号':k,'候选数':len(matches),'候选':[[*key,state,sorted(tags)] for key,(state,tags) in best]},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('ocr',type=Path)
    p.add_argument('--extra',action='append',type=Path,default=[])
    p.add_argument('--limit',type=int,default=8)
    suggest(p.parse_args())
