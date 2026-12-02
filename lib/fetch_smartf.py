# -*- coding: utf-8 -*-
"""Dang nhap sMartF va xuat cac bao cao MTCL2026_V2 - tinh Quang Ngai.

Bao cao lay duoc:
  - NGAY   : MTCL > 2026_V2 > TINH_THANH PHO > NGAY   (cap tinh, dau thang -> hom nay)
  - THANG  : MTCL > 2026_V2 > TINH_THANH PHO > THANG  (luy ke thang)
  - XA     : MTCL > 2026_V2 > PHUONG_XA > NGAY         (cap xa/phuong, mot ngay)
  - 4G     : ran4g > EUTrancell > General              (cap cell 4G, mot ngay)

Chay doc lap: python fetch_smartf.py  (doc cau hinh tu bien moi truong / .env)
"""
import os, sys, time
from playwright.sync_api import sync_playwright

LOGIN="https://smartf.mobifone.vn/auth/login"
REPORT="https://smartf.mobifone.vn/vienthong/hanhchinhhaicapchitiet"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

# JS: chon tinh tren 1 dropdown cu the (giu tuong thich code cu)
SEL_PROV="s=>{for(const o of s.options){if(o.textContent.replace(/\\u00a0/g,' ').trim()=='%s'){s.value=o.value;s.dispatchEvent(new Event('change',{bubbles:true}));break;}}}"

# JS: chon tinh tren BAT KY dropdown nao co option khop (ben hon, khong phu thuoc chi so ctl)
SEL_PROV_ANY="""(prov)=>{
  let done=[];
  document.querySelectorAll("select[id*='ddValue']").forEach(s=>{
    for(const o of s.options){
      if(o.textContent.replace(/\\u00a0/g,' ').trim()==prov){
        s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true})); done.push(s.id); break;
      }
    }
  });
  return done;
}"""


def _click_leaf(p,label):
    loc=p.locator("a.bp3-menu-item:has-text('%s')"%label); n=loc.count()
    for i in range(n):
        el=loc.nth(i); cls=el.get_attribute("class") or ""
        if "dismiss" in cls and el.is_visible():
            el.click(); return True
    for i in range(n):
        el=loc.nth(i)
        if el.is_visible():
            el.click(); return True
    return False


def _hover_first(p, labels):
    for lb in labels:
        loc=p.locator("a.bp3-menu-item:has-text('%s')"%lb)
        if loc.count()>0:
            try:
                loc.first.hover(); return True
            except Exception:
                pass
    return False


def _wait_render(fr,to=120):
    for _ in range(to):
        aw=fr.query_selector("#ReportViewerControl_AsyncWait_Wait")
        st=aw.get_attribute("style") if aw else ""
        if aw is None or "none" in (st or ""): return True
        time.sleep(1)
    raise RuntimeError('Bao cao van dang tai sau 120 giay; khong xuat')


def _open_mtcl_leaf(p, sub_labels, leaf):
    p.click("div.side-menu-button:has-text('MTCL')"); time.sleep(1.5)
    _hover_first(p, ["2026_V2"]); time.sleep(1.5)
    _hover_first(p, sub_labels); time.sleep(1.5)
    _click_leaf(p, leaf); time.sleep(14)
    ifr=p.query_selector("iframe[src*='ReportViewer.aspx']")
    return ifr.content_frame()


def _open_ran4g_general(p):
    found=False
    for lb in ['RAN4G','ran4g','RAN 4G']:
        loc=p.locator('div.side-menu-button').filter(has_text=__import__('re').compile('^'+lb+'$',__import__('re').I))
        if loc.count():loc.first.click();found=True;break
    if not found:raise RuntimeError('Khong tim thay menu RAN4G')
    time.sleep(1.5)
    if not _hover_first(p,['EUTRANCELL','EUTrancell','eUTrancell']):raise RuntimeError('Khong tim thay EUTRANCELL')
    time.sleep(1.5)
    _hover_first(p,['GENERAL','General']);time.sleep(1.5)
    if not _click_leaf(p,'TỪ NGÀY ĐẾN NGÀY'):
        if not _click_leaf(p,'General'):raise RuntimeError('Khong tim thay General/Tu ngay den ngay')
    time.sleep(14)
    for label in ['Từ ngày đến ngày','TỪ NGÀY ĐẾN NGÀY']:
        loc=p.get_by_text(label,exact=True)
        if loc.count() and loc.first.is_visible():
            try:loc.first.click();time.sleep(2)
            except Exception:pass
            break
    ifr=p.query_selector("iframe[src*='ReportViewer.aspx']")
    if not ifr:raise RuntimeError('Khong tim thay iframe bao cao 4G')
    return ifr.content_frame()


def _parameter_fields(fr):
    return fr.evaluate("""() => Array.from(document.querySelectorAll('input[id*=txtValue], select[id*=ddValue]')).filter(e=>e.offsetParent!==null).map(e=>{
      const label=document.querySelector('label[for="'+e.id+'"]');
      const cell=e.closest('td');
      let text=label?label.textContent:'';
      if(!text && cell && cell.previousElementSibling)text=cell.previousElementSibling.textContent;
      if(!text && cell)text=cell.textContent;
      return {id:e.id,label:text.trim(),tag:e.tagName,options:e.options?Array.from(e.options).map(o=>({text:o.textContent.trim(),value:o.value})):[]};
    })""")


def _set_date_range(fr, frm, to):
    from kpi_reader import norm
    fields=_parameter_fields(fr)
    print('[i] Tham so ngay:',[(f['id'],f['label']) for f in fields])
    start=next((f for f in fields if 'tu ngay' in norm(f['label']) or 'from date' in norm(f['label'])),None)
    end=next((f for f in fields if 'den ngay' in norm(f['label']) or 'to date' in norm(f['label'])),None)
    if not start or not end:
        raise RuntimeError('Khong nhan dien duoc TU NGAY/DEN NGAY; khong dien vao o ten cell')
    for field,value in [(start,frm),(end,to)]:
        loc=fr.locator('[id="'+field['id']+'"]')
        loc.fill(value);loc.press('Tab')
        if loc.input_value().strip()!=value:
            raise RuntimeError('Ngay bi reset sau khi nhap: '+field['label'])
    print('[i] Ky NGAY: %s -> %s'%(frm,to))
    return True


def _set_month(fr, from_date, to_date=None):
    from kpi_reader import norm
    import re
    month,_,year=map(int,from_date.split('/'))
    done=set()
    # Refresh fields after each selection: ReportViewer may rebuild controls on change.
    for kind,wanted in [('year',year),('month',month)]:
        fields=_parameter_fields(fr)
        for f in fields:
            label=norm(f['label']).strip(' :')
            match=(label in ('nam','year','tu nam','den nam')) if kind=='year' else (label in ('thang','month','tu thang','den thang'))
            if not match:continue
            loc=fr.locator('[id="'+f['id']+'"]')
            if f['tag']=='SELECT':
                option=next((o for o in f['options'] if re.fullmatch(r'(?:thang |nam )?0?'+str(wanted),norm(o['text']))),None)
                if not option:raise RuntimeError('Khong co ky yeu cau trong '+f['label'])
                loc.select_option(option['value'])
            else:loc.fill(str(wanted));loc.press('Tab')
            done.add(kind);time.sleep(1)
    if done!={'month','year'}:
        # A report using date-range parameters instead of month/year controls.
        labels=[norm(f['label']) for f in _parameter_fields(fr)]
        if any('tu ngay' in x for x in labels) and any('den ngay' in x for x in labels):
            import calendar
            _set_date_range(fr,from_date,to_date or '%d/%d/%d'%(month,calendar.monthrange(year,month)[1],year))
        else:
            raise RuntimeError('Chua chon duoc THANG/NAM. Can anh tham so bao cao THANG; khong xuat ky mac dinh.')
    print('[i] Ky THANG: %02d/%04d'%(month,year))


def _set_province_any(fr, province):
    try:
        return fr.evaluate(SEL_PROV_ANY, province)
    except Exception:
        return []


def _submit(fr):
    for sel in ["#ReportViewerControl_ctl04_ctl00",
                "input[id$='ctl04_ctl00']",
                "input[value*='Xem'], input[title*='Xem']"]:
        el=fr.query_selector(sel)
        if el:
            try:
                el.click(); return True
            except Exception:
                pass
    raise RuntimeError('Khong tim thay nut View Report')


def _export_excel(page, fr, out_path):
    from pathlib import Path
    import openpyxl
    target=Path(out_path);tmp=target.with_name(target.stem+'.download.xlsx')
    target.parent.mkdir(parents=True,exist_ok=True)
    for attempt in range(2):
        with page.expect_download(timeout=90000) as di:
            fr.evaluate("()=>{$find('ReportViewerControl').exportReport('EXCELOPENXML');}")
        di.value.save_as(str(tmp))
        try:
            wb=openpyxl.load_workbook(tmp,read_only=True,data_only=True)
            count=sum(1 for ws in wb for row in ws.iter_rows(values_only=True) if any(v is not None for v in row))
            wb.close()
            if count<2:raise ValueError('File Excel rong/chi co tieu de')
            tmp.replace(target);return
        except Exception as e:
            tmp.unlink(missing_ok=True)
            if attempt:raise RuntimeError('Excel xuat van rong/khong hop le sau retry: '+str(e))
            print('[!] Excel rong; View Report va xuat lai mot lan')
            _submit(fr);time.sleep(6);_wait_render(fr);time.sleep(4)


def _goto_retry(p, url, tries=4, timeout=120000):
    """Mo trang co retry: sMartF doi khi tai rat cham tu server ngoai VN.
    Thu nhieu lan, noi long dieu kien cho tai (commit -> domcontentloaded -> load)."""
    waits = ["commit", "domcontentloaded", "load", "domcontentloaded"]
    last = None
    for i in range(tries):
        try:
            p.goto(url, timeout=timeout, wait_until=waits[i % len(waits)])
            return True
        except Exception as e:
            last = e
            print("[i] Thu mo lai trang (lan %d/%d): %s" % (i + 1, tries, url))
            time.sleep(5)
    raise RuntimeError(
        "Khong mo duoc trang sMartF sau %d lan thu (%s). "
        "Rat co the server GitHub khong truy cap duoc he thong sMartF noi bo MobiFone. "
        "Loi goc: %r" % (tries, url, last))


def _login(p, user, password):
    _goto_retry(p, LOGIN); time.sleep(4)
    p.fill("input[name=username]", user)
    p.fill("input[name=password]", password)
    p.click("button:has-text('\u0110\u0103ng nh\u1eadp')"); time.sleep(8)
    _goto_retry(p, REPORT); time.sleep(10)
    if "auth/login" in p.url and p.query_selector("input[name=username]"):
        raise RuntimeError("Dang nhap sMartF that bai - kiem tra tai khoan/mat khau.")


def run(user, password, out_day, out_month, from_date, to_date, province="Quang Ngai", headless=True):
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=headless, args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
        ctx=b.new_context(viewport={"width":1680,"height":1050}, ignore_https_errors=True, accept_downloads=True, user_agent=UA)
        p=ctx.new_page()
        _login(p, user, password)
        fr=_open_mtcl_leaf(p, ["T\u1ec8NH_TH\u00c0NH PH\u1ed0","T\u1ec8NH_TH\u00c0NH"], "NG\u00c0Y"); time.sleep(2)
        _set_date_range(fr,from_date,to_date)
        if not _set_province_any(fr,province):raise RuntimeError('Khong chon duoc tinh')
        _submit(fr); time.sleep(6); _wait_render(fr); time.sleep(4)
        _export_excel(p, fr, out_day)
        print("[OK] da xuat bao cao NGAY:", out_day)
        _goto_retry(p, REPORT); time.sleep(10)
        fr=_open_mtcl_leaf(p, ["T\u1ec8NH_TH\u00c0NH PH\u1ed0","T\u1ec8NH_TH\u00c0NH"], "TH\u00c1NG"); time.sleep(2)
        _set_month(fr,from_date,to_date)
        if not _set_province_any(fr,province):raise RuntimeError('Khong chon duoc tinh trong bao cao THANG')
        _submit(fr); time.sleep(6); _wait_render(fr); time.sleep(4)
        _export_excel(p, fr, out_month)
        print("[OK] da xuat bao cao THANG:", out_month)
        b.close()


def run_extra(user, password, out_xa, out_4g, xa_date, g4_date, province="Quang Ngai", headless=True):
    """Lay 2 bao cao moi: XA/PHUONG (1 ngay) + cell 4G General (1 ngay).
    xa_date / g4_date dang M/D/YYYY. Tra ve dict {'xa':bool,'g4':bool}."""
    got={"xa": False, "g4": False}
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=headless, args=["--no-sandbox","--disable-blink-features=AutomationControlled"])
        ctx=b.new_context(viewport={"width":1680,"height":1050}, ignore_https_errors=True, accept_downloads=True, user_agent=UA)
        p=ctx.new_page()
        _login(p, user, password)
        try:
            fr=_open_mtcl_leaf(p, ["PH\u01af\u1edcNG_X\u00c3","X\u00c3_PH\u01af\u1edcNG","X\u00c3/PH\u01af\u1edcNG","X\u00c3"], "NG\u00c0Y"); time.sleep(2)
            _set_date_range(fr, xa_date, xa_date)
            if not _set_province_any(fr,province):raise RuntimeError('Khong chon duoc tinh')
            time.sleep(1)
            _submit(fr); time.sleep(6); _wait_render(fr); time.sleep(4)
            _export_excel(p, fr, out_xa)
            got["xa"]=True
            print("[OK] da xuat bao cao XA/PHUONG:", out_xa)
        except Exception as e:
            print("[!] Khong lay duoc bao cao XA/PHUONG:", repr(e))
        try:
            p.goto(REPORT, timeout=60000, wait_until="domcontentloaded"); time.sleep(10)
            fr=_open_ran4g_general(p); time.sleep(2)
            _set_date_range(fr, g4_date, g4_date)
            if not _set_province_any(fr,province):raise RuntimeError('Khong chon duoc tinh')
            time.sleep(1)
            _submit(fr); time.sleep(6); _wait_render(fr); time.sleep(4)
            _export_excel(p, fr, out_4g)
            got["g4"]=True
            print("[OK] da xuat bao cao 4G EUTrancell:", out_4g)
        except Exception as e:
            print("[!] Khong lay duoc bao cao 4G:", repr(e))
        b.close()
    return got


if __name__=="__main__":
    import datetime
    u=os.environ.get("SMARTF_USER"); pw_=os.environ.get("SMARTF_PASS")
    if not u or not pw_:
        sys.exit("Thieu SMARTF_USER / SMARTF_PASS (dat trong .env hoac bien moi truong).")
    today=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=7)).date()
    yday=today-datetime.timedelta(days=1)
    frm="%d/1/%d"%(today.month, today.year)
    to="%d/%d/%d"%(yday.month, yday.day, yday.year)
    yd="%d/%d/%d"%(yday.month, yday.day, yday.year)
    run(u, pw_, "day.xlsx", "month.xlsx", frm, to)
    run_extra(u, pw_, "xa.xlsx", "cell4g.xlsx", yd, yd)
