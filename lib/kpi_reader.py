# -*- coding: utf-8 -*-
"""Read exported MTCL reports by headers, not by fixed column/row numbers."""
import datetime as dt
import re, unicodedata
import openpyxl

def norm(v):
    s=str(v or '').replace('đ','d').replace('Đ','D')
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn').lower().split())

def parse_date(v):
    if isinstance(v,dt.datetime): return v.date()
    if isinstance(v,dt.date): return v
    s=str(v or '').strip()
    if re.fullmatch(r'\d{8}(?:\d{2}){0,3}(?:\.0)?',s):
        try: return dt.datetime.strptime(s[:8],'%Y%m%d').date()
        except ValueError: return None
    for fmt in ['%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%m/%d/%Y','%Y/%m/%d']:
        try: return dt.datetime.strptime(s.split(' ')[0],fmt).date()
        except ValueError: pass
    return None

def parse_period(v):
    d=parse_date(v)
    if d: return d.strftime('%Y-%m')
    s=str(v or '').strip()
    for pat,swap in [(r'^(20\d{2})[-/]?(0?[1-9]|1[0-2])(?:\.0)?$',False),(r'^(0?[1-9]|1[0-2])[/.-](20\d{2})$',True)]:
        m=re.match(pat,s)
        if m:
            y,mo=(m[2],m[1]) if swap else (m[1],m[2])
            return '%04d-%02d'%(int(y),int(mo))
    return None

def number(v):
    if v is None or v=='': return None
    if isinstance(v,(int,float)): return float(v)
    s=str(v).replace('\xa0','').replace(' ','').replace('%','')
    if ',' in s and '.' in s:
        s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
    elif ',' in s:s=s.replace(',','.')
    try:return float(s)
    except ValueError:return None

ALIASES={
 'mtcl':['mtcl_2026','mtcl 2026','mtcl2026'], 'xa':['ty le xa/phuong dat mtcl 2026','ty le xa','ty le phuong'],
 'dg':['danh gia'],'kpi':['htmt_kpi'],'qos':['htmt_qos'],'vhkt':['htmt_vhkt'],
 'mll':['mll_time'],'sotram':['so luong tram','so tram'],'sl_xa':['sl xa','so luong xa','sl phuong'],
 'date':['ngay','date','thoi gian','thang','month'],'province':['tinh/thanh pho','tinh_thanh pho','tinh','province'],
}
def locate(h,key):
    aliases=ALIASES[key]
    for a in aliases:
        for i,s in enumerate(h):
            if s==a:return i
    for a in aliases:
        for i,s in enumerate(h):
            if a in s:
                if key=='date' and any(t in s for t in ['ty le','so ngay']):continue
                if key=='province' and any(t in s for t in ['ty le','so luong','sl ']):continue
                return i
    return None

def table(path):
    wb=openpyxl.load_workbook(path,data_only=True)
    for ws in wb.worksheets:
        # ReportViewer exports may have merged, two-row headers.
        cells={(r,c):ws.cell(r,c).value for r in range(1,min(ws.max_row,40)+1) for c in range(1,ws.max_column+1)}
        for rg in ws.merged_cells.ranges:
            if rg.min_row>40:continue
            value=ws.cell(rg.min_row,rg.min_col).value
            for r in range(rg.min_row,min(rg.max_row,40)+1):
                for c in range(rg.min_col,rg.max_col+1):cells[r,c]=value
        for r in range(1,min(ws.max_row,40)+1):
            for depth in [1,2]:
                h=[norm(' '.join(str(cells.get((rr,c)) or '') for rr in range(r,r+depth))) for c in range(1,ws.max_column+1)]
                ix={k:locate(h,k) for k in ALIASES}
                if ix['mtcl'] is not None and ix['province'] is not None and ix['mll'] is not None:
                    missing=[k for k in ['xa','kpi','qos','vhkt'] if ix[k] is None]
                    if missing:continue
                    rows=[list(v) for v in ws.iter_rows(min_row=r+depth,values_only=True)]
                    print('[i] Header %s: sheet=%s, row=%d, columns=%s'%(str(path).split('/')[-1].split('\\')[-1],ws.title,r,ix))
                    wb.close();return rows,ix
    wb.close()
    raise ValueError('Khong tim thay header MTCL/Tinh/MLL_TIME; khong duoc giu cu roi bao thanh cong')

def read(path,province):
    rows,ix=table(path)
    records=[]
    for row in rows:
        def val(k):
            i=ix.get(k);return row[i] if i is not None and i<len(row) else None
        if norm(province) not in norm(val('province')):continue
        if number(val('mtcl')) is None:continue
        record={k:number(val(k)) for k in ['xa','mtcl','kpi','qos','vhkt','mll','sotram','sl_xa']}
        if any(record[k] is None for k in ['xa','mtcl','kpi','qos','vhkt','mll']):
            raise ValueError('Dong Quang Ngai thieu KPI bat buoc')
        dg=norm(val('dg')).replace(' ','')
        record['dg']='DAT' if (record['mtcl']>=95.5 and record['xa']>=90 and record['mll']<=41.24) else 'KHONG_DAT'
        if record['sotram'] is not None and not record['sotram'].is_integer():
            print('[CANH BAO] So luong tram khong nguyen; khong hien nhu so tram xac nhan')
            record['sotram']=None
        # Some exports have no date label; only accept unambiguous YYYYMMDD in raw row.
        raw=val('date')
        if raw is None:
            candidates=[v for v in row if parse_date(v)]
            if len(candidates)==1:raw=candidates[0]
        records.append((record,raw))
    if not records:raise ValueError('0 dong KPI hop le cua Quang Ngai trong file xuat')
    return records

def read_daily(path,province='Quang Ngai'):
    out={}
    for rec,raw in read(path,province):
        d=parse_date(raw)
        if d is None:raise ValueError('Ngay KPI khong doc duoc/thieu nam: %r'%raw)
        rec['date']=d.strftime('%d/%m/%Y')
        if d in out and out[d]!=rec:raise ValueError('Trung ngay KPI nhung gia tri khac nhau: %s'%d)
        out[d]=rec
    return [out[d] for d in sorted(out)]

def read_monthly(path,province='Quang Ngai'):
    records=read(path,province)
    out=[]
    for rec,raw in records:
        period=parse_period(raw)
        if not period:raise ValueError('Khong xac dinh duoc ky THANG tu bao cao: %r'%raw)
        rec['period']=period;out.append(rec)
    return max(out,key=lambda r:r['period'])
