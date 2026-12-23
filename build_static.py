# -*- coding: utf-8 -*-
"""Lấy dữ liệu sMartF + sheet mất sóng rồi xuất 1 trang TĨNH public/index.html.
Trang tĩnh này tự chứa (nhúng sẵn biểu đồ + dữ liệu), ai mở cũng xem được,
không cần máy chủ chạy nền — hợp để host miễn phí trên GitHub Pages / Netlify.

Chạy trong CI (GitHub Actions) mỗi sáng. Đọc tài khoản từ biến môi trường:
  SMARTF_USER, SMARTF_PASS  (bắt buộc)
  PROVINCE                  (mặc định 'Quang Ngai')
  SHEET_URL                 (tùy chọn)
"""
import os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LIB  = os.path.join(HERE, 'lib')
OUT_DIR = os.path.join(HERE, 'public')
sys.path.insert(0, LIB)
os.makedirs(OUT_DIR, exist_ok=True)

import fetch_smartf, fetch_sheet, build_outputs

# nội suy Chart.js từ static/ (build_outputs đọc từ lib/vendor; ta chỉ định lại)
build_outputs.HERE = LIB  # để build_dashboard tìm template trong lib/

def _inline_chart_into(html):
    return html

def main():
    user = os.environ.get('SMARTF_USER'); pwd = os.environ.get('SMARTF_PASS')
    if not user or not pwd:
        sys.exit('[LỖI] Thiếu SMARTF_USER / SMARTF_PASS trong biến môi trường (GitHub Secrets).')
    province = os.environ.get('PROVINCE', 'Quang Ngai')
    sheet_url = os.environ.get('SHEET_URL', '')
    today = datetime.date.today()
    day_x  = os.path.join(OUT_DIR, 'raw_day.xlsx')
    month_x = os.path.join(OUT_DIR, 'raw_month.xlsx')
    csv_p  = os.path.join(OUT_DIR, 'ds_ms.csv')
    frm = '%d/1/%d' % (today.month, today.year)
    to  = '%d/%d/%d' % (today.month, today.day, today.year)

    print('==> [1/3] Đăng nhập sMartF & xuất báo cáo NGÀY + THÁNG')
    fetch_smartf.run(user, pwd, day_x, month_x, frm, to, province=province, headless=True)
    print('==> [2/3] Tải sheet mất sóng')
    if sheet_url:
        fetch_sheet.download_csv(csv_p, sheet_url)
    else:
        fetch_sheet.download_csv(csv_p)
    ms = fetch_sheet.analyze(csv_p)
    daily, monthly = build_outputs.extract_kpi(day_x, month_x)

    print('==> [4/4] Dựng trang tĩnh public/index.html')
    # vendor chart.js: build_outputs tìm lib/vendor/chart.umd.min.js -> copy từ static
    vend = os.path.join(LIB, 'vendor'); os.makedirs(vend, exist_ok=True)
    import shutil
    _chart_src = os.path.join(HERE, 'static', 'chart.umd.min.js')
    _chart_dst = os.path.join(vend, 'chart.umd.min.js')
    if os.path.exists(_chart_src):
        shutil.copy(_chart_src, _chart_dst)
    else:
        # Không tìm thấy file thư viện biểu đồ trong repo -> tự tải từ CDN
        print('[!] Thiếu static/chart.umd.min.js -> tải Chart.js từ CDN...')
        import urllib.request
        _cdn = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js'
        urllib.request.urlretrieve(_cdn, _chart_dst)
        print('[OK] đã tải Chart.js về', _chart_dst)
    gen_ts = (datetime.datetime.utcnow() + datetime.timedelta(hours=7)).strftime('%d/%m/%Y %H:%M') + ' (giờ VN)'
    # Tab 6: VLR ngày (ngày liền trước) + VLR chuẩn. Lỗi VLR không làm hỏng 5 tab cũ.
    vlr = None; vlr_chuan = None; vlr_x = os.path.join(OUT_DIR, 'raw_vlr.xlsx')
    try:
        import json as _json
        import fetch_vlr, vlr_reader
        _bp = os.path.join(HERE, 'data', 'vlr_chuan.json')
        if os.path.exists(_bp):
            with open(_bp, encoding='utf-8') as _f: vlr_chuan = _json.load(_f)
        _yday = today - datetime.timedelta(days=1)
        print('==> [3/4] Lấy báo cáo VLR SITES NGÀY (%s)' % _yday.strftime('%d/%m/%Y'))
        fetch_vlr.run_vlr(user, pwd, vlr_x, _yday, province=province)
        vlr = vlr_reader.read_vlr(vlr_x, expected_date=_yday)
    except Exception as _e:
        print('[!] Không lấy được VLR (tab 6 sẽ báo chưa có số liệu):', _e)
    out_html = os.path.join(OUT_DIR, 'index.html')
    build_outputs.build_dashboard(daily, monthly, ms, out_html, gen_ts=gen_ts, vlr=vlr, vlr_chuan=vlr_chuan)

    # đổi nút "Cập nhật" (vốn dành cho chat) thành nhãn thông báo tự động
    html = open(out_html, encoding='utf-8').read()
    btn_block = ('<div style="margin-top:14px">\n'
        '<button id="btnUpdate" style="background:#fff;color:#0b3d91;border:none;padding:10px 18px;'
        'border-radius:10px;font-size:14px;font-weight:800;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.18)">'
        '\U0001f504 Cập nhật dữ liệu</button>\n</div>')
    note = ('<div style="margin-top:14px"><span class="badge" style="background:rgba(255,255,255,.28)">'
        '\U0001f552 Dữ liệu tự động cập nhật mỗi sáng 9h (giờ VN)</span></div>')
    html = html.replace(btn_block, note)
    open(out_html, 'w', encoding='utf-8').write(html)

    # dọn file thô, chỉ giữ trang tĩnh để publish
    for f in (day_x, month_x, csv_p, vlr_x):
        try: os.remove(f)
        except OSError: pass
    print('\n\u2705 Xong: %s' % out_html)

if __name__ == '__main__':
    main()
