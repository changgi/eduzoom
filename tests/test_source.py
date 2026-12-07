#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_source.py — EduZoom 소스 정적 검사 (PyQt6·Windows 불필요)

Windows GUI 앱을 아무 OS에서나 검증할 수 있도록 **임포트하지 않고** 소스를 읽어
검사한다. 실행:  python tests/test_source.py
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "eduzoom.py"
README = ROOT / "README.md"
SITE = ROOT / "docs" / "index.html"
REQ = ROOT / "requirements.txt"

PASS = FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(ok), FAIL + (not ok)
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {detail}" if detail else ""))


def main():
    code = SRC.read_text(encoding="utf-8")
    tree = ast.parse(code)
    readme = README.read_text(encoding="utf-8")
    site = SITE.read_text(encoding="utf-8")

    print("═" * 64)
    print(" EduZoom 정적 검사")
    print("═" * 64)

    # 1. 문법
    try:
        compile(code, str(SRC), "exec")
        check("소스 컴파일", True)
    except SyntaxError as ex:
        check("소스 컴파일", False, str(ex))

    # 2. 버전 일치 (소스 ↔ README)
    m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', code)
    version = m.group(1) if m else None
    check("APP_VERSION 상수", bool(version), version or "없음")
    check("README 버전 == APP_VERSION", f"**버전**: {version}" in readme, f"기대 {version}")

    # 3. 진입점 가드 (import만으로 앱이 뜨지 않게)
    check("`if __name__==\"__main__\": main()` 가드",
          'if __name__=="__main__": main()' in code)

    # 4. 텍스트 파일 열기는 모두 encoding 명시 (Windows cp949 사고 방지)
    opens, bad_opens = 0, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
            opens += 1
            if not any(k.arg == "encoding" for k in node.keywords):
                bad_opens.append(node.lineno)
    check(f"open() 전부 encoding= 지정 ({opens}곳)", not bad_opens,
          "누락 줄: " + ", ".join(map(str, bad_opens)) if bad_opens else "")

    # 5. 맨 except 금지 (설정 손상 원인을 삼키지 않게)
    bares = [n.lineno for n in ast.walk(tree)
             if isinstance(n, ast.ExceptHandler) and n.type is None]
    check("맨 `except:` 없음", not bares, "줄: " + ", ".join(map(str, bares)) if bares else "")

    # 6. 캡처 저장 경로가 한 곳(pictures_dir)으로 모였는지
    home_calls = [n.lineno for n in ast.walk(tree)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and isinstance(n.func.value, ast.Name) and n.func.value.id == "Path"
                  and n.func.attr == "home"]
    check("Path.home() 호출은 설정·사진 폴더 폴백 2곳", len(home_calls) == 2, f"줄: {home_calls}")
    check("사진 폴더는 QStandardPaths 우선",
          "QStandardPaths.writableLocation" in code
          and "PicturesLocation" in code)
    check("_save_capture 헬퍼 사용", code.count("_save_capture(") == 4,  # 정의 1 + 호출 3
          f"{code.count('_save_capture(')}곳")

    # 7. 설정 저장이 원자적(임시 파일 → 교체)인지
    check("설정 원자적 저장(.tmp → replace)",
          '.tmp"' in code and "tmp.replace(CONFIG_FILE)" in code)

    # 8. 비Windows에서 조용히 죽지 않고 이유를 말하는지
    check("비Windows 실행 차단 + 안내", 'sys.platform != "win32"' in code)

    # 9. 의존성 선언
    req = REQ.read_text(encoding="utf-8")
    check("requirements.txt 에 PyQt6", "PyQt6" in req)
    third = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            third.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            third.add(node.module.split(".")[0])
    extra = sorted(t for t in third if t not in sys.stdlib_module_names)
    check("외부 의존성은 PyQt6 뿐", extra == ["PyQt6"], str(extra))

    # 10. 문서가 말하는 줄 수 == 실제 줄 수 (문서·코드 드리프트 감지)
    actual = len(code.splitlines())
    claims = set()
    for text in (readme, site):
        for raw in re.findall(r"([0-9][0-9,]*)\s*줄", text):
            n = int(raw.replace(",", ""))
            if n >= 100:   # '설치 3줄' 같은 문구 제외
                claims.add(n)
    wrong = sorted(c for c in claims if c != actual)
    check("문서의 줄 수 표기 == 실제", not wrong,
          f"실제 {actual}줄 · 문서 {wrong}" if wrong else f"{actual}줄")

    # 11. README가 실행 스크립트·테스트를 안내하는지
    check("README: run.bat 안내", "run.bat" in readme)
    check("README: tests/ 안내", "tests/" in readme)

    print("─" * 64)
    print(f" 결과: {PASS} PASS / {FAIL} FAIL")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
