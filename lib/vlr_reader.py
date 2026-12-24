# -*- coding: utf-8 -*-
"""Đọc báo cáo '1Thuê bao VLR > SITES > Ngày' và file VLR chuẩn theo tên cột."""
import datetime as dt
import re
import openpyxl
from kpi_reader import norm, number, parse_period

PROV = 'Quang Ngai'

def _txt(v):
    if v is None: return ''
    return str(v).strip()

def _is_site_header(h):
    return h == 'site' or 'site name' in h or h == 'ten site' or h.startswith('site name')

def _is_total_header(h):
    return h in ('total', 'tong', 'tong cong', 'total vlr', 'vlr total', 'vlr')

def _find_header(rows):
    """Tìm dòng tiêu đề có cột Site và cột TOTAL / băng 2G..5G."""
    for ri, row in enumerate(rows[:60]):
        hs = [norm(c) for c in row]
        if not any(_is_site_header(h) for h in hs):
            continue
        nxt = [norm(c) for c in rows[ri + 1]] if ri + 1 < len(rows) else []
        # Ghép tiêu đề 2 dòng nếu cột site / tổng / băng nằm ở dòng dưới.
        merged = []
        for i in range(max(len(hs), len(nxt))):
            a = hs[i] if i < len(hs) else ''
            b = nxt[i] if i < len(nxt) else ''
            if b in ('2g','3g','4g','5g') or b in ('total','tong','tong cong'):
                merged.append(b)
            else:
                merged.append(a or b)
        has_metric = any(h in ('total','tong','tong cong') for h in merged) or any(h in ('2g','3g','4g','5g') for h in merged)
        if has_metric:
            return ri, merged
    raise ValueError('Khong tim thay tieu de bao cao VLR (Site Name / TOTAL)')

def _date_candidates(raw):
    if isinstance(raw, dt.datetime): return [raw.date()]
    if isinstance(raw, dt.date): return [raw]
    s = str(raw or '').strip()
    if not s: return []
    if re.fullmatch(r'\d{8}(?:\d{2}){0,3}(?:\.0)?', s):
        try: return [dt.datetime.strptime(s[:8], '%Y%m%d').date()]
        except ValueError: return []
    out = []
    for fmt in ['%d/%m/%Y','%m/%d/%Y','%Y-%m-%d','%d-%m-%Y','%Y/%m/%d']:
        try:
            d = dt.datetime.strptime(s.split(' ')[0], fmt).date()
            if d not in out: out.append(d)
        except ValueError:
            pass
    return out

def _pick_date(raw, expected=None, strict=False):
    cands = _date_candidates(raw)
    if not cands:
        if strict: raise ValueError('Khong doc duoc ngay bao cao VLR: %r' % (raw,))
        return None
    if expected in cands: return expected
    return cands[0]

def _num(v):
    n = number(v)
    return n

def _clean(n):
    if n is None: return 0
    return int(round(n)) if abs(n - round(n)) < 1e-9 else round(n, 2)

def _find_col(hs, test):
    for i, h in enumerate(hs):
        if test(h): return i
    return None

def _read_rows(path, province=PROV):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    if not rows:
        raise ValueError('File bao cao VLR rong')
    hi, hs = _find_header(rows)
    ix = {
        'site': _find_col(hs, _is_site_header),
        'tinh': _find_col(hs, lambda h: h == 'tinh' or h.startswith('tinh/') or h == 'province'),
        'xa': _find_col(hs, lambda h: 'phuong/xa' in h or 'xa/phuong' in h or h in ('xa','phuong','ward','commune')),
        'ngay': _find_col(hs, lambda h: h in ('ngay','date','ngay bao cao')),
        'thang': _find_col(hs, lambda h: h in ('thang','month','ky')),
        'total': _find_col(hs, _is_total_header),
    }
    for b in ('2g','3g','4g','5g'):
        ix[b] = _find_col(hs, lambda h, b=b: h == b)
    if ix['site'] is None:
        raise ValueError('Khong tim thay cot Site Name')
    if ix['total'] is None and all(ix[b] is None for b in ('2g','3g','4g','5g')):
        raise ValueError('Khong tim thay cot TOTAL / 2G..5G')
    if ix['total'] is None and (ix['xa'] is None or ix['tinh'] is None):
        raise ValueError('Khong du cot de doi chieu VLR')
    def get(row, k):
        i = ix.get(k)
        return row[i] if i is not None and i < len(row) else None
    records = []
    dates = set()
    for row in rows[hi + 1:]:
        if all(c is None or str(c).strip() == '' for c in row):
            continue
        site = _txt(get(row, 'site'))
        ward = _txt(get(row, 'xa'))
        if not site and not ward:
            continue
        if norm(site) in ('tong','total','tong cong','total cong'):
            continue
        if ix['tinh'] is not None:
            tv = get(row, 'tinh')
            if not tv or norm(province) not in norm(tv):
                continue
        if ix['ngay'] is not None:
            raw_date = get(row, 'ngay')
            if raw_date not in (None, ''):
                cands = _date_candidates(raw_date)
                if not cands:
                    raise ValueError('Khong doc duoc cot Ngay cua bao cao VLR: %r' % (raw_date,))
                for d in cands: dates.add(d)
        bands = {b: _num(get(row, b)) for b in ('2g','3g','4g','5g')}
        total = _num(get(row, 'total'))
        if total is None:
            if any(v is not None for v in bands.values()):
                total = sum(v or 0 for v in bands.values())
            else:
                continue
        key = site if site else '(Chưa gán) ' + (ward or '')
        records.append({
            'site': key.strip(),
            'xa': ward,
            't2': _clean(bands['2g']), 't3': _clean(bands['3g']),
            't4': _clean(bands['4g']), 't5': _clean(bands['5g']),
            'total': _clean(total),
            '_ngay': get(row, 'ngay'), '_thang': get(row, 'thang'),
        })
    if not records:
        raise ValueError('Bao cao VLR khong co dong Quang Ngai hop le')
    if len(dates) > 1:
        raise ValueError('Bao cao VLR chua nhieu ngay: ' + ', '.join(sorted(d.isoformat() for d in dates)))
    return records, (next(iter(dates)) if dates else None), bool(ix['ngay'] is not None)

def _aggregate(records):
    out = {}
    for r in records:
        k = r['site']
        if k in out:
            a = out[k]
            for f in ('t2','t3','t4','t5','total'):
                a[f] = _clean((a.get(f) or 0) + (r.get(f) or 0))
            if r.get('xa'):
                wards = [w for w in (a.get('xa') or '').split(' / ') if w]
                if r['xa'] not in wards: wards.append(r['xa']); a['xa'] = ' / '.join(wards)
        else:
            out[k] = {k2: r[k2] for k2 in ('site','xa','t2','t3','t4','t5','total')}
    sites = sorted(out.values(), key=lambda x: x['site'])
    return sites

def read_vlr(path, province=PROV, expected_date=None):
    """Đọc báo cáo VLR NGÀY. expected_date là datetime.date (ngày liền trước)."""
    records, d, has_date_col = _read_rows(path, province)
    if d is None:
        if expected_date is not None:
            d = expected_date
            date_source = 'ngay_yeu_cau'
        else:
            raise ValueError('Bao cao VLR khong co cot Ngay; hay truyen ngay du lieu')
    else:
        date_source = 'cot_ngay'
    if expected_date is not None and d != expected_date:
        raise ValueError('Bao cao VLR co ngay %s, khac ngay can lay %s' % (d.strftime('%d/%m/%Y'), expected_date.strftime('%d/%m/%Y')))
    sites = _aggregate(records)
    total = _clean(sum(s['total'] for s in sites))
    return {
        'date': d.strftime('%d/%m/%Y'),
        'date_iso': d.isoformat(),
        'date_source': date_source,
        'sites': sites,
        'summary': {'sites': len(sites), 'total': total},
    }

def read_baseline(path, province=PROV):
    """Đọc file VLR chuẩn (báo cáo Tháng). Trả về dict kèm danh sách site chuẩn."""
    records, _, _ = _read_rows(path, province)
    periods = set()
    for r in records:
        p = parse_period(r.get('_thang'))
        if p: periods.add(p)
    if len(periods) > 1:
        raise ValueError('File VLR chuan co nhieu ky thang: ' + ', '.join(sorted(periods)))
    period = next(iter(periods)) if periods else ''
    sites = _aggregate(records)
    label = ''
    if period:
        y, m = period.split('-'); label = 'VLR chuẩn tháng %s/%s' % (m, y)
    return {
        'period': period,
        'label': label or 'VLR chuẩn',
        'sites': sites,
        'summary': {'sites': len(sites), 'total': _clean(sum(s['total'] for s in sites))},
    }
