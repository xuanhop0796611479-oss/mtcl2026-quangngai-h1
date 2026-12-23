"""Windows updater. Secrets are stored only in the OS credential vault."""
import sys,json,os,argparse,urllib.request,urllib.error,base64,webbrowser,configparser
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'lib'));sys.path.insert(0,str(ROOT/'scripts'))
for stream in (sys.stdout,sys.stderr):
    try:stream.reconfigure(encoding='utf-8',errors='replace')
    except Exception:pass
SERVICE='MTCL2026.InternalUpdater'

def config():
    cfg=configparser.ConfigParser()
    p=ROOT/'cauhinh.ini'
    if p.exists():cfg.read(p,encoding='utf-8-sig')
    return dict(cfg['MTCL']) if cfg.has_section('MTCL') else {}

def vault():
    import keyring
    backend=keyring.get_keyring()
    if 'windows' not in type(backend).__module__.lower():
        raise RuntimeError('Can Windows Credential Manager. Khong luu mat khau vao file van ban.')
    return keyring

def setup():
    import getpass
    k=vault();old=config()
    user=input('Tai khoan sMartF: ').strip()
    password=getpass.getpass('Mat khau sMartF (khong hien khi go): ')
    if not user or not password:raise ValueError('Khong duoc de trong tai khoan/mat khau')
    repo=input('GitHub repo OWNER/REPO (bo trong neu chi xem tren may): ').strip()
    token=getpass.getpass('GitHub fine-grained token, Contents Read/Write (bo trong neu khong day): ') if repo else ''
    k.set_password(SERVICE,'smartf:'+user,password)
    if token:k.set_password(SERVICE,'github:'+repo,token)
    cfg=configparser.ConfigParser();cfg['MTCL']={'smartf_user':user,'github_repo':repo,'github_branch':old.get('github_branch','main')}
    with (ROOT/'cauhinh.ini').open('w',encoding='utf-8') as f:cfg.write(f)
    print('[OK] Mat khau/token da luu trong Windows Credential Manager; cauhinh.ini chi co ten tai khoan/repo.')

def push(payload,cfg):
    repo=cfg.get('github_repo','').strip()
    if not repo:
        print('[CHUA DAY] Chua khai bao repo GitHub. Ban xem truoc da co; Vercel chua duoc cap nhat.');return False
    import re
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',repo):raise ValueError('Repo phai la OWNER/REPO')
    token=vault().get_password(SERVICE,'github:'+repo)
    if not token:raise ValueError('Chua luu GitHub token; chay 0_CauHinhBaoMat.bat')
    branch=cfg.get('github_branch','main')
    from urllib.parse import quote
    url='https://api.github.com/repos/'+repo+'/contents/data/kpi.json'
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'MTCL2026-Updater'}
    sha=None
    try:
        with urllib.request.urlopen(urllib.request.Request(url+'?ref='+quote(branch,safe=''),headers=headers),timeout=45) as r:sha=json.load(r)['sha']
    except urllib.error.HTTPError as e:
        if e.code!=404:raise RuntimeError('GitHub GET loi HTTP %d. Kiem tra repo/token/branch.'%e.code)
    content=json.dumps(payload,ensure_ascii=False,indent=2).encode('utf-8')
    obj={'message':'KPI validated '+payload['daily'][-1]['date'],'content':base64.b64encode(content).decode(),'branch':branch}
    if sha:obj['sha']=sha
    req=urllib.request.Request(url,data=json.dumps(obj).encode(),headers=dict(headers,**{'Content-Type':'application/json'}),method='PUT')
    try:
        with urllib.request.urlopen(req,timeout=45) as r:result=json.load(r)
    except urllib.error.HTTPError as e:raise RuntimeError('GitHub PUT loi HTTP %d; Vercel chua duoc cap nhat.'%e.code)
    print('[OK] Da day kpi.json hop le len GitHub; commit '+result['commit']['sha'][:10]);return True

def preview(payload):
    import fetch_sheet,build_outputs
    ms={'summary':{'records':0,'total_min':0,'ongoing':0,'sites':0},'longest':[],'freq':[],'cause':{},'net':{},'ongoing_list':[]}
    errors=list(payload.get('update_status',{}).get('errors',[]))
    try:
        csv=ROOT/'data'/'ds_ms.csv';fetch_sheet.download_csv(str(csv));ms=fetch_sheet.analyze(str(csv))
    except Exception:errors.append('Khong tai duoc DS_MS; cac so 0 o tab mat song khong phai so lieu xac nhan.')
    status=dict(payload.get('update_status',{}),errors=errors)
    base=None
    bp=ROOT/'data'/'vlr_chuan.json'
    if bp.exists():
        try:base=json.loads(bp.read_text(encoding='utf-8'))
        except Exception:base=None
    out=ROOT/'preview_dashboard.html'
    build_outputs.build_dashboard(payload['daily'],payload['monthly'],ms,str(out),xa_fail=payload.get('xa_fail'),cell4g=payload.get('cell4g'),xa_date=payload.get('xa_date'),cell4g_date=payload.get('cell4g_date'),update_status=status,vlr=payload.get('vlr'),vlr_chuan=base)
    if '--no-open' not in sys.argv and '--auto' not in sys.argv:webbrowser.open(out.as_uri())
    print('[OK] Da tao preview_dashboard.html')

def main():
    cfg=config()
    if '--setup' in sys.argv:setup();return
    if '--from-files' in sys.argv:
        from update_pipeline import reporting_window,commit_main,apply_extra,save
        first,last=reporting_window();data=ROOT/'data'
        payload=commit_main(data,data/'day.xlsx',data/'month.xlsx',first,last)
        errors=apply_extra(payload,data/'xa.xlsx' if (data/'xa.xlsx').exists() else None,data/'cell4g.xlsx' if (data/'cell4g.xlsx').exists() else None,last)
        save(payload,data/'kpi.json',errors)
    else:
        user=cfg.get('smartf_user','');password=vault().get_password(SERVICE,'smartf:'+user) if user else None
        if not password:raise ValueError('Chua cau hinh tai khoan bao mat. Chay 0_CauHinhBaoMat.bat truoc.')
        import build_kpi
        payload=build_kpi.main(user,password)
    preview(payload)
    if push(payload,cfg):print('[XONG] KPI chinh da kiem tra dung ky va da day GitHub. Kiem tra Vercel Production Ready.')

if __name__=='__main__':
    try:main()
    except Exception as e:
        print('[LOI] '+str(e));print('[DUNG] Khong bao thanh cong. Gui capnhat_log.txt va file Excel de kiem tra.');sys.exit(1)
