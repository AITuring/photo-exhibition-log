"""Read metadata locally, propose time segments and export a private review queue."""
import argparse, json, csv, shutil, subprocess, sys, os
from pathlib import Path
from datetime import datetime

EXT=set('jpg jpeg heic heif png tif tiff webp avif arw nef nrw cr2 cr3 raf orf pef rw2 dng srw iiq 3fr'.split())
def fail(msg):
    raise SystemExit(msg)

def scan(args):
    if not shutil.which('exiftool'):
        fail('请先安装 ExifTool 并加入 PATH，或用现成元数据清单制作复核表。')
    roots=[Path(x).resolve() for x in args.folders]
    if not all(p.is_dir() for p in roots) or args.gap<=0:
        fail('目录不存在或分组间隔无效')
    paths=set()
    for root in roots:
        for base,dirs,files in os.walk(root,onerror=lambda e:fail(str(e))):
            dirs[:]=[d for d in dirs if not d.startswith('.')]
            if args.subfolders_only and Path(base)==root:
                continue
            for f in files:
                p=Path(base)/f
                if not f.startswith('.') and p.suffix.lower()[1:] in EXT and not p.is_symlink() and p.is_file():
                    paths.add(p)
    if not paths:fail('没有找到符合范围的照片')
    paths=sorted(paths)
    rows=[]; unknown=[]; outside=0
    for start in range(0,len(paths),80):
        batch=paths[start:start+80]
        tags=['-DateTimeOriginal','-OffsetTimeOriginal','-Model','-CreateDate']
        if args.gps:tags+=['-GPSLatitude','-GPSLongitude']
        result=subprocess.run(['exiftool','-j','-n','-charset','filename=utf8',*tags,*map(str,batch)],stdout=subprocess.PIPE)
        if result.returncode>1:fail('ExifTool 读取失败')
        meta={Path(m['SourceFile']):m for m in json.loads(result.stdout)}
        for p in batch:
            m=meta.get(p,{})
            try:
                t=datetime.strptime(str(m.get('DateTimeOriginal',''))[:19],'%Y:%m:%d %H:%M:%S')
            except ValueError:
                unknown.append(dict(path=str(p),metadata=m));continue
            if t.year!=args.year:
                outside+=1;continue
            rows.append((t,p,m))
    groups=[]
    for t,p,m in sorted(rows):
        if not groups or p.parent!=prev.parent or t.date()!=last.date() or (t-last).total_seconds()>60*args.gap:
            groups.append([])
        groups[-1].append(dict(path=str(p),time=t.isoformat(),metadata=m))
        prev,last=p,t
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=False)
    private={'undated':unknown,'outside_year':outside,'segments':{}}
    with (out/'review.csv').open('w',encoding='utf-8-sig',newline='') as f, (out/'samples.jsonl').open('w',encoding='utf8') as samples:
        w=csv.writer(f)
        w.writerow('段号 日期 起时 止时 城市 场馆 展名 类型 状态 证据'.split())
        for n,g in enumerate(groups,1):
            key=f'S{n:05}'
            private['segments'][key]=g
            w.writerow([key,g[0]['time'][:10],g[0]['time'][11:],g[-1]['time'][11:],'','','','','待核',''])
            for i in sorted({0,1,len(g)//4,len(g)//2,len(g)*3//4,len(g)-2,len(g)-1}):
                if 0<=i<len(g):
                    print(json.dumps([key+'-'+str(i+1),g[i]['path']],ensure_ascii=False),file=samples)
    (out/'private.json').write_text(json.dumps(private,ensure_ascii=False),encoding='utf8')
    print(dict(files=len(paths),in_year=len(rows),outside_year=outside,undated=len(unknown),segments=len(groups)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folders',nargs='+')
    p.add_argument('--year',type=int,required=True)
    p.add_argument('--gap',type=float,default=15)
    p.add_argument('--out',required=True)
    p.add_argument('--gps',action='store_true')
    p.add_argument('--subfolders-only',action='store_true')
    scan(p.parse_args())
