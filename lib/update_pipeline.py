"""Validate report provenance before publishing. Never relabel cached records as fresh."""
import datetime as dt
import json
from pathlib import Path
from kpi_reader import parse_date, read_daily, read_monthly
import build_outputs

def vn_today():
    return (dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=7)).date()

def reporting_window(today=None):
    today=today or vn_today();first=today.replace(day=1);last=today-dt.timedelta(days=1)
    if last<first:
        raise ValueError('Ngay dau thang: chua co ngay hoan tat trong thang moi; khong gan du lieu thang truoc vao thang moi')
    return first,last

def validate_main(daily,monthly,first,last):
    dates=[parse_date(x.get('date')) for x in daily]
    if not dates or any(d is None or d<first or d>last for d in dates):
        raise ValueError('Bao cao NGAY rong/sai ky; can %s -> %s'%(first,last))
    if max(dates)!=last:
        raise ValueError('Bao cao NGAY chua den ngay yeu cau %s; ngay cuoi thuc te %s'%(last,max(dates)))
    period=first.strftime('%Y-%m')
    if not monthly or monthly.get('period')!=period:
        raise ValueError('Bao cao THANG sai/khong ro ky: %s; yeu cau %s'%((monthly or {}).get('period'),period))
    return sorted(daily,key=lambda x:parse_date(x['date'])),monthly

def commit_main(data_dir,day,month,first,last):
    data_dir=Path(data_dir);p=data_dir/'kpi.json'
    prev=json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}
    daily,monthly=validate_main(read_daily(day),read_monthly(month),first,last)
    payload=dict(prev,daily=daily,monthly=monthly)
    return payload

def apply_extra(payload,xa=None,g4=None,expected=None):
    errors=[]
    for kind,path in [('xa',xa),('g4',g4)]:
        if path is None:continue
        try:
            if kind=='xa':records,raw=build_outputs.extract_xa_fail(path)
            else:records,raw=build_outputs.extract_4g_zero(path)
            date=parse_date(raw)
            if date!=expected:raise ValueError('Ngay so lieu %r khac ngay yeu cau %s'%(raw,expected))
            if kind=='xa':payload['xa_fail']=records;payload['xa_date']=date.strftime('%d/%m/%Y')
            else:payload['cell4g']=records;payload['cell4g_date']=date.strftime('%d/%m/%Y')
        except Exception as e:errors.append('%s: %s'%(kind,e))
    return errors

def save(payload,path,errors=None):
    stamp=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=7)).isoformat(timespec='seconds')
    payload['updated']=stamp
    payload['update_status']={'main':'validated','errors':errors or [],'checked_at':stamp}
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp.json');tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
