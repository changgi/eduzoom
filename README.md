# EduZoom · 강의용 화면 확대·주석 오버레이

> 🔗 **쇼케이스 사이트**: https://eduzoom.archives.ai.kr/ · 저장소는 **public** 입니다.

강의·발표 중 화면 어디서나 **확대(Zoom)·그리기·형광펜·프리즈·렌즈·캡처**를 즉시 쓰는
Windows 데스크톱 오버레이 도구입니다. 파워포인트 슬라이드쇼, PDF 전체화면, 브라우저 F11
같은 전체화면 앱 위에서도 단축키가 동작하도록 Windows 저수준 키보드 훅을 보조로 사용합니다.

- **버전**: 3.1.1 (`eduzoom.py` 단일 파일, 1,356줄)
- **스택**: Python 3.10+ · PyQt6 · ctypes/win32 (Windows 전용)
- **라이선스**: MIT (원저자 표기 `chgsong`)

---

## 출처 (세션)

- **Claude 웹세션**: 「강의 녹화 후편집 줌 작업 자동화」 (`/chat/8758c761-705a-4077-9173-fa99b45399e3`, 2026-02-22~24, 32개 메시지)
- **추출 원본**: 세션 아티팩트 `eduzoom.py` (세션 최종본 v3.1, 63KB) — 2026-12-06 내려받아 레포화한 뒤 v3.1.1로 보강(한글·OneDrive 경로·UTF-8 설정)
- 세션에서 밟은 함정과 해결(README 하단 "설계 노트"에 그대로 기록):
  1. `QShortcut(ApplicationShortcut)`은 위젯이 `hide()`되면 죽는다 → 패널을 숨기지 않고 화면 밖으로 이동
  2. 전체화면 앱에서는 Qt 단축키가 먹통 → `SetWindowsHookExW(WH_KEYBOARD_LL)` 전역 훅을 **보조 수단으로만** 추가(기존 코드 유지)
  3. 훅 콜백은 `QTimer.singleShot(0, fn)`으로 Qt 메인 스레드에 전달(스레드 안전)

---

## 설치·실행

가장 간단한 방법은 실행 스크립트입니다. 처음 실행하면 `.venv` 생성과 `requirements.txt` 설치까지 알아서 합니다.

```bat
run.bat            :: 명령 프롬프트 — 더블클릭해도 됩니다
```

```powershell
.\run.ps1           # PowerShell — .\run.ps1 -Reinstall 로 .venv 재생성
```

직접 설치하려면:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python eduzoom.py
```

- **Windows 10/11 전용**입니다(`ctypes.wintypes`, `SetWindowsHookExW` 사용). macOS/Linux에서 실행하면 이유를 알려 주고 바로 종료합니다.
- 실행하면 화면 우측에 플로팅 패널이 뜨고 트레이 아이콘으로 상주합니다.
- 설정은 `%USERPROFILE%\.eduzoom\settings.json`에 저장(패널 위치, 색, 굵기, 프리셋 등).
  한글 사용자 이름이나 OneDrive 리디렉션 경로에서도 안전하도록 **UTF-8로 쓰고, 임시 파일에 쓴 뒤 교체**합니다.
- 캡처(`I`×2, `K`×2, `F`×2)는 Windows가 알려 주는 **실제 사진 폴더**(`QStandardPaths`)에 저장합니다.
  `Pictures`가 OneDrive 안으로 옮겨졌거나 폴더 이름이 한글이어도 그 위치를 따릅니다. 저장 실패는 상태줄에 표시됩니다.

---

## 단축키 (v3.1.1)

| 키 | 동작 | 비고 |
|---|---|---|
| `D` | 그리기 토글 | 더블탭 = 그린 것 전체 지우기 |
| `Z` / `X` | 커서 위치 확대 / 축소 | 최대 10배, 스텝 0.3 |
| `H` | 형광펜 토글 | `Tab`으로 모드 순환(링→스포트→십자→글로우) |
| `U` | 마커(형광펜) 토글 | 더블탭 = 끄기 |
| `G` | 렌즈 토글 | 더블탭 = 끄기 |
| `F` | 프리즈(화면 정지) | 더블탭 = 스크린샷 |
| `I` | `I` 두 번(350ms 이내) = **전체 화면 캡처** | `Pictures/eduzoom_full_YYYYMMDDHHMMSS.png` |
| `K` | `K` 두 번 = **활성 창만 캡처** | `Pictures/eduzoom_win_YYYYMMDDHHMMSS.png` |
| `1`~`8` | 펜·형광펜·화살표·사각형·타원·직선·텍스트·번호 | |
| `E` | 지우개 | |
| `R` `B` `W` `Y` `O` | 색: 빨강·파랑·흰색·노랑·주황 | |
| `+` `=` `-` | 선 굵기 ±1 (1~40px) | |
| `PgUp` / `PgDn` | 페이지(주석 레이어) 이동 | |
| `Ctrl+Z` / `Ctrl+Shift+Z`(=`Ctrl+Y`) | 실행 취소 / 다시 실행 | |
| `Delete` | 현재 페이지 주석 전체 삭제 | |
| `Esc` | 단계적 해제(도구 → 확대 → 오버레이) | |
| `L` / `C` / `P` | 프리셋: Lecture / Coding / Presentation | 강의·코딩·발표용 기본값 |
| `Ctrl+X` | 프로그램 종료 | 트레이 메뉴 `Quit`과 동일 |

전체화면 앱(PPT 슬라이드쇼·PDF·F11)에서는 Qt 단축키가 아니라 전역 훅이 키를 잡아 동작합니다.
모든 키는 `CallNextHookEx`로 다른 프로그램에 그대로 전달되므로 타이핑을 방해하지 않습니다.

## 패널

- 상단 버튼: `─` 최소화(트레이로, 오버레이는 계속 활성) · `□` 패널 폭 340↔500 · `✕` 최소화와 동일
- 탭: 도구 / 형광펜(색 6종·굵기 8~40px·투명도 10~80%) / 설정
- 트레이: 싱글클릭 = 패널 표시/숨기기, 더블클릭 = 표시+포커스, 우클릭 = Show Panel · Zoom Reset · Draw · Marker · HL · Freeze · Lens · Save · Quit

## 설계 노트 (재사용 가치가 있는 부분)

1. **오버레이는 마우스만 받는다** — `WA_TransparentForMouseEvents` 상태에서는 단축키를 받을 수 없어, 단축키는 항상 보이는 패널 창에 등록합니다.
2. **패널을 `hide()`하지 않는다** — 숨기면 `ApplicationShortcut`도 함께 죽으므로 `move(-9999,-9999)`로 화면 밖 이동.
3. **전역 훅은 보조** — 훅만으로 전체를 바꾸면 (v5에서 겪은) 중복 입력·포커스 문제가 생깁니다. 기존 QShortcut을 유지하고 전체화면에서만 훅이 실질적으로 동작하게 두는 것이 안정적입니다.
4. **더블탭 판정은 타이머로** — `I`·`K`·`F`·`D`는 350ms 내 두 번째 입력을 더블탭으로 처리해 단일 키와 충돌하지 않습니다.
5. **경로는 시스템에 묻는다** — 캡처 폴더를 `Path.home()/"Pictures"`로 고정하면 OneDrive·한글 사용자명 PC에서 빗나갑니다. `QStandardPaths`가 돌려주는 사진 폴더를 씁니다.
6. **설정은 원자적으로** — `settings.json.tmp`에 UTF-8로 쓴 뒤 `replace()`로 교체합니다. 저장 중 앱이 죽어도 반쯤 잘린 설정이 남지 않고, 읽다 실패하면 지우지 않고 `.bak`으로 남긴 뒤 기본값으로 시작합니다.

## 검증 (tests/ · CI)

```bat
python -m py_compile eduzoom.py
python tests/test_source.py    :: 어느 OS나 — 문법·버전·인코딩·경로 규칙 정적 검사
python tests/test_runtime.py   :: Windows + PyQt6 — 설정 왕복·손상 복구·PNG 저장
```

- `test_source.py`는 앱을 임포트하지 않고 소스를 읽어 검사합니다: 버전 일치, `open()`의 `encoding=` 누락, 맨 `except:`, 캡처 경로 단일화, 문서가 말하는 줄 수와 실제 줄 수.
- `test_runtime.py`는 **한글·공백이 들어간 사용자 경로**에서 설정을 저장·복원하고, 깨진 설정을 `.bak`으로 보관하는지, 캡처가 실제 PNG로 떨어지는지 확인합니다.
- CI는 `.github/workflows/ci.yml`에서 push·PR마다 실행됩니다 — `static`(ubuntu/windows × Python 3.10·3.12, 컴파일 + `test_source.py`)과 `runtime`(windows + PyQt6, 임포트 스모크 + `test_runtime.py`). Windows 콘솔 인코딩은 `PYTHONIOENCODING=utf-8`·`PYTHONUTF8=1`로 고정했습니다. 2026-12-07 최신 커밋 기준 두 잡 모두 초록입니다.
- 게이트(`.github/workflows/ci.yml` `gates` 잡, ubuntu · Python 3.12) — ① 게이트 자기시험 `python3 scripts/gate_selftest.py`: `tests/test_source.py` 에 결함을 넣어 실제로 멈추는지 4케이스(깨끗한 상태 1 + `APP_VERSION` 드리프트 · `open()` encoding 누락 · 비Windows 차단 뒤집기 3) ② 문서–코드 수치 동기화 `python3 scripts/verify_doc_sync.py --gate`: README·`docs/index.html` 의 `eduzoom.py` **1,356줄** · 버전 **3.1.1** · 선 굵기 **1~40px**를 저장소 실물과 대조합니다.

## 강의 활용

- KoFIU·공공AX 같은 온라인 특강에서 화면 공유 중 특정 표·문장을 확대해 짚을 때
- 녹화 후편집 없이 라이브로 밑줄·동그라미를 그려 설명할 때
- 캡처(`I`×2, `K`×2)로 강의 중 화면을 바로 `Pictures`에 남겨 자료로 재사용할 때

— Soli Deo Gloria —
