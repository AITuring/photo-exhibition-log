"""Offline catalog lookup and confirmed-visit summaries. Python 3.9+."""
import argparse, csv, json, re, unicodedata
from pathlib import Path
from datetime import date, time
from collections import defaultdict, Counter

def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def norm(x):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',x or '').casefold())

def venue(x):
    return {'浙博':'浙江省博物馆','上博':'上海博物馆','苏博':'苏州博物馆','南博':'南京博物院','陕历博':'陕西历史博物馆','首博':'首都博物馆','浙博之江':'浙江省博物馆之江馆区','浙江省博物馆之江馆':'浙江省博物馆之江馆区',
            '故宫':'故宫博物院','辽博':'辽宁省博物馆','国博':'中国国家博物馆','上博东馆':'上海博物馆东馆',
            '苏博本馆':'苏州博物馆本馆','苏博西馆':'苏州博物馆西馆'}.get(x.strip(),x.strip())

def catalog(path):
    if path.suffix.lower()=='.csv':
        yield from read(path)
    else:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data,list):raise ValueError('需要 Watermark 或 Gallery 展览数组')
        for r in data:
            yield {'场馆':r.get('museum') or r.get('museum_name'),'城市':r.get('city'),
                   '展名':r.get('title') or r.get('name'),'类型':r.get('类型'),
                   '展期起':r.get('start_date') or r.get('exhibition_start_at'),
                   '展期止':r.get('end_date') or r.get('exhibition_end_at')}

def dates(row,d):
    b,e=[str(row.get(k) or '')[:10] for k in ('展期起','展期止')]
    try:
        lo,hi=map(date.fromisoformat,(b,e))
        if lo<hi:return ('展期内' if lo<=d<=hi else '展期冲突') if d else '有展期'
    except ValueError:pass
    if d and ((b and b>d.isoformat()) or (e and e<d.isoformat())) and not (b and e):return '展期冲突'
    return '展期未知'

def lookup(a):
    matches=[]
    mkey,qkey,city=norm(venue(a.museum)),norm(a.q),norm(a.city)
    for path in [Path(__file__).resolve().parents[1]/'references'/'catalog.csv',*a.extra]:
        for r in catalog(path):
            m,t=r.get('场馆') or r.get('展厅'),r.get('展名')
            if not m or not t:continue
            if mkey and mkey not in norm(venue(m)) and mkey not in norm(r.get('展厅')):continue
            if city and city not in norm(r.get('城市')):continue
            if qkey and qkey not in norm(t) and qkey not in norm(r.get('异名')):continue
            if a.kind and a.kind!=r.get('类型'):continue
            if a.source and a.source not in (r.get('来源') or path.name).split('、'):continue
            b,e=[str(r.get(k) or '')[:10] for k in ('展期起','展期止')]
            state=dates(r,a.date)
            if a.year and ((b and b[:4]>a.year) or (e and e[:4]<a.year)):continue
            if a.strict and state!='展期内':continue
            item=[r.get('城市'),m,t,r.get('类型') or '未分类',b+'~'+e,state,r.get('展厅'),r.get('来源') or path.name,r.get('其他展期'),r.get('展讯ID')]
            matches.append(((state=='展期冲突',state!='展期内',r.get('类型')!='常设' if a.date else False,-int(b[:4]) if b[:4].isdigit() else 0,m,t),item))
    print('匹配',len(matches),'条')
    for _,item in sorted(matches,key=lambda pair:pair[0])[a.offset:a.offset+a.limit]:
        print(' | '.join(x for x in item if x))

def summary(a):
    visits=defaultdict(set); shows=defaultdict(set); kinds={}
    pending=Counter(); missing=0; names={}
    for i,r in enumerate(read(a.review),2):
        status=r['状态'].strip()
        if status!='已确认':
            pending[status or '待核']+=1;continue
        d=date.fromisoformat(r['日期'].strip())
        if d.year!=a.year:raise ValueError(f'第{i}行不在目标年份')
        if r.get('起时') and r.get('止时') and time.fromisoformat(r['起时'])>time.fromisoformat(r['止时']):
            raise ValueError(f'第{i}行起止颠倒，请按日拆分')
        m=venue(r['场馆']);t=r['展名'].strip();k=r['类型'].strip()
        if not m or not r['证据'].strip():raise ValueError(f'第{i}行缺场馆或证据')
        visits[m].add(d.isoformat())
        if not t:
            missing+=1;continue
        if k not in ('特展','常设') or not norm(t):raise ValueError(f'第{i}行请核对类型与展名')
        key=(m,norm(t))
        if kinds.setdefault(key,k)!=k:raise ValueError(f'第{i}行展览类别冲突')
        shows[key].add(d.isoformat());names[key]=t
    counts=Counter(kinds.values())
    result={'年份':a.year,'看展天数':len(set().union(*visits.values())),'场馆数':len(visits),
            '到馆次数':sum(map(len,visits.values())),'常设':counts['常设'],'特展':counts['特展'],
            '展览总数':len(shows),'仅确认到馆的行数':missing,'未计入的行':dict(pending)}
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    def export(file,headers,rows):
        with (out/file).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(headers)
            for row in rows:
                w.writerow([("'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')) else x) for x in row])
    export('场馆.csv',['场馆','到馆次数'],sorted(((m,len(days)) for m,days in visits.items()),key=lambda p:(-p[1],p[0])))
    export('展览.csv',['场馆','展名','类型','参观天数'],[(key[0],names[key],kinds[key],len(shows[key])) for key in sorted(shows)])
    text=json.dumps(result,ensure_ascii=False,indent=2)
    (out/'统计.json').write_text(text,encoding='utf8');print(text)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(required=True)
    q=s.add_parser('find');q.set_defaults(run=lookup)
    for key in ('museum','city','q'):q.add_argument('--'+key,default='')
    q.add_argument('--date',type=date.fromisoformat)
    q.add_argument('--source');q.add_argument('--year')
    q.add_argument('--strict',action='store_true')
    q.add_argument('--kind',choices=['常设','特展'])
    q.add_argument('--limit',type=int,default=30);q.add_argument('--offset',type=int,default=0)
    q.add_argument('--extra',action='append',type=Path,default=[])
    r=s.add_parser('stats');r.set_defaults(run=summary)
    r.add_argument('review');r.add_argument('--year',type=int,required=True);r.add_argument('--out',required=True)
    a=p.parse_args()
    if getattr(a,'strict',False) and not a.date:p.error('--strict 需配合 --date')
    a.run(a)
