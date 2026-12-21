"""輸出產生測試：HTML 與 Excel 能由目前資料產生，關鍵內容正確。"""
import shutil
from pathlib import Path

import openpyxl

from insider.build import __main__ as build_main

ROOT = Path(__file__).resolve().parent.parent


def test_build_outputs(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(ROOT / "data", data, ignore=shutil.ignore_patterns("raw"))
    (tmp_path / "reports").mkdir()
    if (ROOT / "reports/backtest_summary.json").exists():
        shutil.copy(ROOT / "reports/backtest_summary.json", tmp_path / "reports")
    assert build_main.main(["--data-dir", str(data), "--out-dir", str(tmp_path)]) == 0
    html = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert "__" not in html.replace("__proto__", "")  # 佔位符都已替換
    assert "不構成" in html and "每日追蹤" in html and "#f6f7fb" in html  # 免責、追蹤分頁、淺色背景
    wb = openpyxl.load_workbook(tmp_path / "reports/台股跌深內部人加碼精選20檔_2026-12.xlsx")
    assert wb.sheetnames[0] == "精選20檔" and "每日追蹤" in wb.sheetnames and "候選池82檔" in wb.sheetnames
    ws = wb["評分明細"]
    assert ws["V3"].value == "=ROUND(K3+L3+M3+N3+O3-U3,1)" and ws["B3"].value == "6191"
    assert wb["方法與免責"]["A1"].value == "篩選流程"
