# -*- coding: utf-8 -*-
"""Lay bao cao VLR theo Site (VLR chuẩn hằng ngày):
  Viễn Thông > Báo cáo chi tiết > 1Thuê bao VLR > SITES > Ngày
  Từ ngày = Đến ngày = ngày liền trước, Tỉnh = Quang Ngai, TTML/Phường-Xã/Site = All.

Dung lai toan bo cach dang nhap / xuat Excel cua fetch_smartf.py (cung he thong sMartF).
Chi chay duoc tren may noi bo MobiFone (hoac GitHub Actions co ket noi noi bo).

Chay thu tay (tren may noi bo):
  python lib/fetch_vlr.py --date 2026-12-21 --out vlr.xlsx --headed
  python lib/fetch_vlr.py --date 2026-12-21 --out vlr.xlsx --debug   # luu anh man hinh neu loi
"""
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone

from playwright.sync_api import sync_playwright

import fetch_smartf as fs

# Nhan cac nut/nhom menu co the gap tren thanh ben cua sMartF (thu lan luot).
ROOT_LABELS = ['1Thuê bao VLR', '1. Thuê bao VLR', 'Thuê bao VLR', 'THUÊ BAO VLR', 'VLR', 'Viễn Thông']
SUB_GROUPS = [
    ['Báo cáo chi tiết', 'BÁO CÁO CHI TIẾT', 'Bao cao chi tiet'],
    ['1Thuê bao VLR', '1. Thuê bao VLR', 'Thuê bao VLR', 'THUÊ BAO VLR'],
    ['SITES', 'Sites', 'SITE', 'Site'],
]
LEAF_LABELS = ['Ngày', 'NGÀY', '1.Ngày', '1. Ngày']
TAB_LABELS = ['1.Ngày', '1. Ngày']

# Chon tinh theo text da bo dau (bao cao co the ghi 'Quang Ngai' hoac 'Quảng Ngãi').
SEL_PROV_NORM = r"""(prov)=>{
  const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D')
    .replace(/\u00a0/g,' ').replace(/\s+/g,' ').trim().toLowerCase();
  const want=norm(prov);
  const sels=Array.from(document.querySelectorAll("select[id*='ddValue']")).filter(s=>s.offsetParent!==null);
  const done=[];
  const choose=(s,exact)=>{
    for(const o of s.options){
      const t=norm(o.textContent);
      if((exact && t===want) || (!exact && t.includes(want))){
        s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true}));
        done.push({id:s.id, text:o.textContent.trim()}); return true;
      }
    }
    return false;
  };
  // Vong 1: khop chinh xac
  for(const s of sels){ if(choose(s,true)) break; }
  // Vong 2: chua khop thi tim theo chua chuoi (vd 'Quang Ngai (QN)')
  if(!done.length){ for(const s of sels){ if(choose(s,false)) break; } }
  return done;
}"""


def _menu_buttons(p):
    try:
        return p.evaluate("() => Array.from(document.querySelectorAll('div.side-menu-button')).map(e=>e.textContent.replace(/\\s+/g,' ').trim()).filter(Boolean)")
    except Exception:
        return []


def _visible_items(p):
    try:
        return p.evaluate("() => Array.from(document.querySelectorAll('a.bp3-menu-item')).filter(e=>e.offsetParent!==null).map(e=>e.textContent.replace(/\\s+/g,' ').trim()).filter(Boolean).slice(0,80)")
    except Exception:
        return []


def _click_root(p):
    for lb in ROOT_LABELS:
        loc = p.locator('div.side-menu-button').filter(
            has_text=re.compile(r'^\s*' + re.escape(lb) + r'\s*$', re.I))
        if loc.count():
            loc.first.click();
            print('[i] Da mo nhom menu: %s' % lb)
            return lb
    loc = p.locator('div.side-menu-button').filter(has_text=re.compile(r'VLR', re.I))
    if loc.count():
        loc.first.click()
        print('[i] Da mo nhom menu (chua VLR): %s' % loc.first.text_content())
        return loc.first.text_content()
    return None


def _hover_menu(p, labels):
    """Hover (hoac click neu can) menu item dang hien. Tra ve True neu thay."""
    for lb in labels:
        loc = p.locator("a.bp3-menu-item:has-text('%s')" % lb)
        n = loc.count()
        for i in range(n):
            el = loc.nth(i)
            try:
                if not el.is_visible():
                    continue
                el.hover()
                return True
            except Exception:
                pass
    return False


def _open_vlr_ngay(p):
    """Mo bao cao 1Thuê bao VLR > SITES > Ngày, tra ve frame ReportViewer."""
    btns = _menu_buttons(p)
    print('[i] Menu trai (%d nut): %s' % (len(btns), ', '.join(btns[:30])))
    if _click_root(p) is None:
        raise RuntimeError('Khong tim thay nhom menu VLR tren thanh ben sMartF (xem log Menu trai)')
    time.sleep(1.5)

    for group in SUB_GROUPS:
        if _hover_menu(p, group):
            time.sleep(1.0)

    clicked = None
    for leaf in LEAF_LABELS:
        if fs._click_leaf(p, leaf):
            clicked = leaf
            break
    if clicked is None:
        items = _visible_items(p)
        print('[i] Menu item dang mo:', items)
        raise RuntimeError('Khong bam duoc muc "Ngày" trong menu VLR; xem log de chinh selector')
    print('[i] Da chon bao cao VLR SITES > %s' % clicked)
    time.sleep(14)

    # Mot so ban bao cao co tab '1.Ngày' nam ngoai iframe
    for lb in TAB_LABELS:
        loc = p.get_by_text(lb, exact=True)
        for i in range(loc.count()):
            try:
                if loc.nth(i).is_visible():
                    loc.nth(i).click(); time.sleep(4)
                    break
            except Exception:
                pass

    ifr = p.wait_for_selector("iframe[src*='ReportViewer.aspx']", timeout=90000)
    time.sleep(2)
    fr = ifr.content_frame()
    if fr is None:
        raise RuntimeError('Khong lay duoc noi dung iframe bao cao VLR')
    # Tab '1.Ngày' ben trong bao cao (neu co)
    for lb in TAB_LABELS:
        try:
            loc = fr.get_by_text(lb, exact=True)
            if loc.count():
                loc.first.click(); time.sleep(4)
                break
        except Exception:
            pass
    ifr = p.query_selector("iframe[src*='ReportViewer.aspx']")
    if ifr is None:
        raise RuntimeError('Iframe bao cao VLR khong con sau khi chon tab')
    return ifr.content_frame()


def _set_dates_vlr(fr, frm, to):
    """Dien 'Tu ngay'/'Den ngay' theo nhan o (khong phu thuoc phien ban fetch_smartf)."""
    try:
        ids = fr.evaluate(r"""() => {
          const out={from:null,to:null,all:[]};
          document.querySelectorAll("input[id*='txtValue']").forEach(inp=>{
            if(inp.offsetParent===null) return;
            let lab=''; const td=inp.closest('td');
            if(td){ let p=td.previousElementSibling; for(let k=0;k<2&&p;k++){ const t=(p.textContent||'').replace(/\s+/g,' ').trim(); if(t){lab=t;break;} p=p.previousElementSibling; } }
            const n=lab.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
            out.all.push(inp.id+' <= '+lab.slice(0,30));
            if(!out.to && /den ngay|to date/.test(n)) out.to=inp.id;
            else if(!out.from && /tu ngay|from date/.test(n)) out.from=inp.id;
          });
          return out;
        }""")
        print('[i] O ngay VLR:', (ids or {}).get('all'))
        if ids and ids.get('from') and ids.get('to'):
            for key, val in (('from', frm), ('to', to)):
                loc = fr.locator('#' + ids[key])
                loc.fill(val); loc.press('Tab')
                if loc.input_value().strip() != val:
                    raise RuntimeError('Ngay bi reset sau khi nhap: ' + key)
            return True
    except Exception as e:
        print('[!] Dien ngay VLR theo nhan loi:', repr(e))
    return fs._set_date_range(fr, frm, to)


def _fmt(day):
    if isinstance(day, str):
        return day.strip()
    return '%d/%d/%d' % (day.month, day.day, day.year)   # M/D/YYYY - dung dinh dang sMartF


def run_vlr(user, password, out_path, day, province='Quang Ngai', headless=True):
    """Xuat bao cao VLR SITES NGAY cho 1 ngay (day = date hoac chuoi M/D/YYYY)."""
    user = user or os.environ.get('SMARTF_USER')
    password = password or os.environ.get('SMARTF_PASS')
    if not user or not password:
        raise ValueError('Thieu tai khoan sMartF (SMARTF_USER / SMARTF_PASS)')
    dstr = _fmt(day)
    print('[i] Lay bao cao VLR SITES NGAY: %s | Tinh %s' % (dstr, province))
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=headless, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = b.new_context(viewport={"width": 1680, "height": 1050}, ignore_https_errors=True,
                            accept_downloads=True, user_agent=fs.UA)
        p = ctx.new_page()
        try:
            fs._login(p, user, password)
            fr = _open_vlr_ngay(p)
            time.sleep(2)
            _set_dates_vlr(fr, dstr, dstr)
            done = []
            try:
                done = fr.evaluate(SEL_PROV_NORM, province) or []
            except Exception as e:
                print('[!] Chon tinh loi:', repr(e))
            print('[i] Tinh da chon:', done)
            if not done:
                try:
                    fields = fs._parameter_fields(fr)
                    print('[i] Tham so bao cao VLR:', [(f['id'], f['label'], f.get('options')[:5] if f['tag'] == 'SELECT' else '') for f in fields])
                except Exception:
                    try:
                        info = fr.evaluate("() => Array.from(document.querySelectorAll(\"select[id*='ddValue']\")).map(s=>({id:s.id,opts:Array.from(s.options).slice(0,8).map(o=>o.textContent.trim())}))")
                        print('[i] Select VLR:', info)
                    except Exception:
                        pass
                raise RuntimeError('Khong chon duoc Tinh Quang Ngai trong bao cao VLR')
            time.sleep(1)
            fs._submit(fr); time.sleep(6); fs._wait_render(fr); time.sleep(4)
            fs._export_excel(p, fr, str(out_path))
            print('[OK] Da xuat bao cao VLR:', out_path)
            return str(out_path)
        finally:
            try:
                b.close()
            except Exception:
                pass


def _shot(p, path):
    try:
        p.screenshot(path=path, full_page=True)
        print('[i] Anh man hinh loi:', path)
    except Exception:
        pass


if __name__ == '__main__':
    import argparse
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    ap = argparse.ArgumentParser(description='Lay bao cao VLR SITES Ngay tu sMartF')
    ap.add_argument('--date', default='', help='Ngay bao cao YYYY-MM-DD (mac dinh: hom qua)')
    ap.add_argument('--out', default='vlr.xlsx', help='File Excel ket qua')
    ap.add_argument('--province', default='Quang Ngai')
    ap.add_argument('--headed', action='store_true', help='Hien trinh duyet (xem truc tiep)')
    ap.add_argument('--debug', action='store_true', help='Luu anh man hinh neu loi')
    a = ap.parse_args()
    if a.date:
        d = datetime.strptime(a.date, '%Y-%m-%d').date()
    else:
        d = (datetime.now(timezone.utc) + timedelta(hours=7)).date() - timedelta(days=1)
    try:
        run_vlr(None, None, a.out, d, province=a.province, headless=not a.headed)
    except Exception as e:
        print('[LOI]', e)
        sys.exit(1)
