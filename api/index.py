# -*- coding: utf-8 -*-
import os, sys, re, json, urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "lib"))

import fetch_sheet
import build_outputs

REFRESH_SEC = int(os.environ.get("REFRESH_SEC", "900"))   # 15 phut


def _load_kpi():
    p = ROOT / "data" / "kpi.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        return d
    return {}


def _load_vlr_chuan():
    # VLR chuan (bao cao VLR thang) - chi doc, thieu thi tab 6 hien "Chua co du lieu VLR chuan".
    p = ROOT / "data" / "vlr_chuan.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _download_csv():
    import io
    sid=os.environ.get('SHEET_ID') or fetch_sheet.SHEET_ID
    gid=os.environ.get('SHEET_GID') or fetch_sheet.GID
    url='https://docs.google.com/spreadsheets/d/%s/export?format=csv&gid=%s'%(sid,gid)
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=30) as r:data=r.read()
    if not data or data.lstrip().startswith(b'<'):raise RuntimeError('DS_MS khong tra ve CSV')
    return io.BytesIO(data)


def _inject_head(html):
    if 'http-equiv="refresh"' in html or "http-equiv='refresh'" in html:
        return html
    inject = ('<meta http-equiv="refresh" content="%d">'
              '<meta name="viewport" content="width=device-width, initial-scale=1">'
              % REFRESH_SEC)
    m = re.search(r"<head[^>]*>", html, re.IGNORECASE)
    if m:
        return html[:m.end()] + inject + html[m.end():]
    m = re.search(r"<html[^>]*>", html, re.IGNORECASE)
    if m:
        return html[:m.end()] + "<head>" + inject + "</head>" + html[m.end():]
    return "<head>" + inject + "</head>" + html


def _render_html():
    kpi=_load_kpi()
    status=dict(kpi.get('update_status') or {})
    errors=list(status.get('errors') or [])
    try:ms=fetch_sheet.analyze(_download_csv())
    except Exception:
        ms={'summary':{'records':0,'total_min':0,'ongoing':0,'sites':0},'longest':[],'freq':[],'cause':{},'net':{},'ongoing_list':[]}
        errors.append('DS_MS chua tai duoc; so 0 o tab mat song khong phai so lieu xac nhan.')
    status['errors']=errors
    html=build_outputs.build_dashboard(kpi.get('daily',[]),kpi.get('monthly'),ms,None,
        xa_fail=kpi.get('xa_fail',[]),cell4g=kpi.get('cell4g',{}),
        xa_date=kpi.get('xa_date',''),cell4g_date=kpi.get('cell4g_date',''),update_status=status,
        vlr=kpi.get('vlr'),vlr_chuan=_load_vlr_chuan())
    return _inject_head(html)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            body = _render_html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "public, max-age=0, s-maxage=60")
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            msg = "Khong dung duoc dashboard. Kiem tra Vercel Function Logs va data/kpi.json."
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg.encode("utf-8"))
