#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_runtime.py — EduZoom 실행 검사 (Windows + PyQt6 필요)

검사 항목
  1) 설정 저장/복원 — 사용자 이름이 한글인 경로, 값이 한글인 경우
  2) 손상된 settings.json — 지우지 않고 .bak으로 남기고 기본값으로 시작
  3) 캡처 저장 헬퍼(_save_capture) — 실제 PNG 저장, 실패는 상태줄에 표시

실행:  python tests/test_runtime.py   (QT_QPA_PLATFORM=offscreen 자동 설정)
"""
import json
import os
import sys
import tempfile
import types
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if sys.platform != "win32":
    print("SKIP: Windows 전용 실행 검사 (현재 플랫폼: %s)" % sys.platform)
    sys.exit(0)

import eduzoom  # noqa: E402
from PyQt6.QtGui import QColor, QPixmap  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

PASS = FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(ok), FAIL + (not ok)
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {detail}" if detail else ""))


def use_temp_config(root: Path):
    eduzoom.CONFIG_DIR = root / ".eduzoom"
    eduzoom.CONFIG_FILE = eduzoom.CONFIG_DIR / "settings.json"


def main():
    print("═" * 64)
    print(" EduZoom 실행 검사")
    print("═" * 64)

    # 사용자 이름이 한글·공백인 Windows 경로를 흉내 낸다
    root = Path(tempfile.mkdtemp(prefix="eduzoom_test_")) / "사용자 송창기"
    root.mkdir(parents=True, exist_ok=True)
    use_temp_config(root)

    # ── 1. 설정 저장/복원 ──
    s = eduzoom.Settings(preset="강의용", zoom_step=0.4, hl_mode="ring")
    s.save()
    check("설정 파일 생성", eduzoom.CONFIG_FILE.exists(), str(eduzoom.CONFIG_FILE))
    raw = eduzoom.CONFIG_FILE.read_bytes()
    try:
        text = raw.decode("utf-8")
        decoded = True
    except UnicodeDecodeError:
        text, decoded = "", False
    check("설정 파일이 UTF-8", decoded)
    check("한글 값이 이스케이프 없이 저장", "강의용" in text)
    check("JSON 파싱", json.loads(text)["preset"] == "강의용" if decoded else False)
    check("임시 파일(.tmp)이 남지 않음",
          not eduzoom.CONFIG_FILE.with_name("settings.json.tmp").exists())

    loaded = eduzoom.Settings.load()
    check("복원 값 일치", loaded == s, f"{loaded.preset!r} / zoom_step {loaded.zoom_step}")

    # ── 2. 손상된 설정 ──
    eduzoom.CONFIG_FILE.write_text("{ 깨진 json", encoding="utf-8")
    fallback = eduzoom.Settings.load()
    check("깨진 설정 → 기본값", fallback == eduzoom.Settings())
    check("깨진 설정 → .bak 보관",
          eduzoom.CONFIG_FILE.with_name("settings.json.bak").exists())

    # ── 3. 캡처 저장 헬퍼 ──
    app = QApplication.instance() or QApplication([])  # noqa: F841
    msgs = []
    stub = types.SimpleNamespace(status=types.SimpleNamespace(emit=msgs.append))
    px = QPixmap(64, 48)
    px.fill(QColor("#FF6B35"))

    pics = root / "사진"
    eduzoom.pictures_dir = lambda: pics
    fp = eduzoom.Overlay._save_capture(stub, px, "eduzoom_full", "Full capture")
    check("PNG 실제 저장", bool(fp) and fp.exists(), str(fp))
    check("파일 이름 규칙", bool(fp) and fp.name.startswith("eduzoom_full_") and fp.suffix == ".png")
    check("PNG 시그니처", bool(fp) and fp.exists() and fp.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n")
    check("성공 상태 메시지", bool(msgs) and "Full capture" in msgs[-1], msgs[-1] if msgs else "")

    blocker = root / "폴더가_아님"
    blocker.write_text("x", encoding="utf-8")
    eduzoom.pictures_dir = lambda: blocker
    failed = eduzoom.Overlay._save_capture(stub, px, "eduzoom", "Saved")
    check("저장 실패 시 None", failed is None)
    check("저장 실패가 상태줄에 보임", "실패" in msgs[-1], msgs[-1])

    print("─" * 64)
    print(f" 결과: {PASS} PASS / {FAIL} FAIL")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
