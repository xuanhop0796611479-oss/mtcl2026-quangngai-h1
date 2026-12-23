# -*- coding: utf-8 -*-
"""Tạo data/vlr_chuan.json từ file 'VLR chuẩn.xlsx' (báo cáo VLR theo Site, kỳ Tháng).
Cách dùng: python scripts/build_vlr_baseline.py "VLR_chuan.xlsx"
"""
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'lib'))
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass

import vlr_reader

def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'VLR_chuẩn.xlsx'
    if not src.exists():
        print('[LOI] Khong tim thay file VLR chuan:', src); sys.exit(1)
    base = vlr_reader.read_baseline(str(src))
    out = ROOT / 'data' / 'vlr_chuan.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(base, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('[OK] Da tao', out)
    print('     Ky:', base['period'], '|', base['label'])
    print('     So site:', base['summary']['sites'], '| Tong VLR:', f"{base['summary']['total']:,}".replace(',', '.'))

if __name__ == '__main__':
    main()
