"""Verify pinned raw sources and prepare isolated, precision-preserving databases."""
import base64, concurrent.futures, hashlib, json, re, shutil, subprocess
from pathlib import Path
import duckdb
import pandas as pd
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
UP = ROOT.parent / 'pneuma-seeker-untouched'
REF = ROOT / 'reference'

def xlsx_frame(path, skip=0):
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        ss=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        rows=[]
        for r in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//m:sheetData/m:row',ns):
            if int(r.get('r'))<=skip: continue
            cells={}
            for c in r:
                v=c.find('m:v',ns)
                if v is None: continue
                col=0
                for ch in re.sub('[0-9]','',c.get('r')): col=26*col+ord(ch)-64
                cells[col-1]=ss[int(v.text)] if c.get('t')=='s' else float(v.text)
            rows.append(cells)
    width=max(max(r,default=0) for r in rows)+1
    matrix=[[r.get(i,None) for i in range(width)] for r in rows]
    names=[];counts={}
    for i,v in enumerate(matrix[0]):
        v=str(v) if v else f'Unnamed: {i}'
        count=counts.get(v,0);counts[v]=count+1
        names.append(v if count==0 else f'{v}.{count}')
    frame=pd.DataFrame(matrix[1:],columns=names).dropna(how='all')
    return frame.drop(columns=[c for c in frame if c.startswith('Unnamed:') and frame[c].isna().all()])

def main():
    items=json.loads((REF/'pinned_tree.json').read_text())
    def fetch(item):
        domain=item['path'].split('/')[1];name=Path(item['path']).name
        target=REF/'raw'/domain/name;target.parent.mkdir(parents=True,exist_ok=True)
        def valid(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['sha']
        if target.exists() and valid(target.read_bytes()):return
        local=UP/'data_src'/domain/'dataset'/name
        if local.exists() and valid(local.read_bytes()): data=local.read_bytes()
        else:
            obj=json.loads(subprocess.check_output(['gh','api','repos/mitdbg/Kramabench/git/blobs/'+item['sha']]))
            data=base64.b64decode(obj['content'])
        assert valid(data),name
        target.write_bytes(data)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(fetch,items))
    audit=[]
    for domain in ['archeology','environment']:
        dst=ROOT/'datasets'/domain;dst.mkdir(parents=True,exist_ok=True)
        source=UP/'src/pneuma_seeker/services/db/datasets'/domain
        dbpath=dst/(domain+'.db')
        if dbpath.exists():
            if (ROOT/'results').exists():raise RuntimeError('Results exist; refuse to overwrite datasets')
            dbpath.unlink()
        shutil.copy2(source/(domain+'.db'),dbpath);shutil.copy2(source/'metadata.csv',dst/'metadata.csv')
        with duckdb.connect(str(dbpath)) as db:
            for item in [x for x in items if x['path'].split('/')[1]==domain]:
                raw=REF/'raw'/domain/Path(item['path']).name
                if raw.suffix=='.txt':continue
                table=re.sub(r'[^a-z0-9_]','_',raw.stem.lower())
                if raw.suffix=='.xlsx': frame=xlsx_frame(raw,5 if raw.stem=='climateMeasurements' else 0)
                elif 'beach_datasheet' in raw.name:
                    frame=pd.read_csv(raw,skiprows=2)
                    # Existing import uses flattened headers; preserve its names.
                    frame=frame.dropna(how='all')
                else:frame=pd.read_csv(raw)
                old=db.execute(f'SELECT * FROM "{table}"').df()
                assert frame.shape==old.shape,(raw.name,frame.shape,old.shape)
                frame.columns=old.columns
                db.register('pinned_frame',frame)
                db.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM pinned_frame')
                audit.append({'source':item['path'],'git_blob':item['sha'],'table':table,'rows':len(frame),'columns':list(frame.columns)})
    (REF/'data_audit.json').write_text(json.dumps(audit,indent=2))
    print('Prepared pinned databases:',len(audit),'tables',flush=True)

if __name__=='__main__':main()
