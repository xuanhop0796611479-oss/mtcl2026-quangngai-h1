"""Fetch on the internal network. Fail without changing kpi.json if main reports fail validation."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'lib'))
import fetch_smartf
from update_pipeline import reporting_window,commit_main,apply_extra,save

def main(user=None,password=None):
    user=user or os.environ.get('SMARTF_USER');password=password or os.environ.get('SMARTF_PASS')
    if not user or not password:raise ValueError('Thieu tai khoan sMartF. Chay 2_ChayCapNhat.bat tren may noi bo.')
    first,last=reporting_window()
    fmt=lambda d:'%d/%d/%d'%(d.month,d.day,d.year)
    data=ROOT/'data';data.mkdir(exist_ok=True)
    day=data/'day.new.xlsx';month=data/'month.new.xlsx';xa=data/'xa.new.xlsx';g4=data/'cell4g.new.xlsx'
    for p in (day,month,xa,g4):p.unlink(missing_ok=True)
    print('[i] Ky can lay: %s -> %s; THANG %s'%(first,last,first.strftime('%Y-%m')))
    fetch_smartf.run(user,password,str(day),str(month),fmt(first),fmt(last))
    payload=commit_main(data,day,month,first,last)
    print('[OK] Da kiem tra KPI NGAY/THANG: %d ngay; ngay cuoi %s'%(len(payload['daily']),payload['daily'][-1]['date']))
    errors=[]
    try:
        got=fetch_smartf.run_extra(user,password,str(xa),str(g4),fmt(last),fmt(last))
        errors+=apply_extra(payload,xa if got.get('xa') else None,g4 if got.get('g4') else None,last)
        if not got.get('xa'):errors.append('XA chua tai duoc; giu nguyen ngay so lieu cu')
        if not got.get('g4'):errors.append('4G chua tai duoc; giu nguyen ngay so lieu cu')
    except Exception as e:errors.append('Bao cao bo sung: '+str(e))
    save(payload,data/'kpi.json',errors)
    day.replace(data/'day.xlsx');month.replace(data/'month.xlsx')
    for p,dest in [(xa,'xa.xlsx'),(g4,'cell4g.xlsx')]:
        if p.exists():p.replace(data/dest)
    for e in errors:print('[CANH BAO]',e)
    print('[OK] kpi.json da luu voi KPI chinh dung ky. Bao cao bo sung co ngay so lieu rieng.')
    return payload

if __name__=='__main__':
    try:main()
    except Exception as e:
        print('[LOI] %s\n[STOP] Khong ghi de kpi.json, khong day du lieu cu len GitHub.'%e)
        sys.exit(1)
