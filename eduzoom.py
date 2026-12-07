#!/usr/bin/env python3
"""
EduZoom v3.1 - Real-time Presentation Enhancer for Educators
Author : chgsong  |  License: MIT

v3.1 Fix: All keyboard shortcuts now work via QShortcut on Panel
window. Overlay only handles mouse events when in draw/zoom mode.
"""
import sys, math, json, time, threading, datetime, ctypes, ctypes.wintypes
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from enum import Enum, auto

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QSystemTrayIcon, QMenu,
    QColorDialog, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
    QSlider, QFrame, QCheckBox, QTabWidget
)
from PyQt6.QtCore import (
    Qt, QTimer, QPoint, QRect, pyqtSignal, QPointF, QRectF, QStandardPaths
)
from PyQt6.QtGui import (
    QPainter, QColor, QCursor, QPixmap, QPen, QBrush, QFont, QIcon,
    QAction, QPainterPath, QRadialGradient, QLinearGradient,
    QConicalGradient, QKeySequence, QShortcut
)

if sys.platform != "win32":
    raise SystemExit(
        "EduZoom은 Windows 10/11 전용입니다 "
        "(ctypes.wintypes · SetWindowsHookExW 사용). macOS/Linux에서는 실행되지 않습니다."
    )

APP_NAME="EduZoom"; APP_VERSION="3.1.1"; APP_AUTHOR="chgsong"
CONFIG_DIR=Path.home()/".eduzoom"; CONFIG_FILE=CONFIG_DIR/"settings.json"


def pictures_dir() -> Path:
    """캡처 저장 폴더. Windows의 실제 '사진' 폴더를 따른다.

    Path.home()/"Pictures" 로 고정하면 OneDrive로 리디렉션됐거나
    사용자 이름이 한글인 PC에서 엉뚱한 곳에 저장될 수 있어
    QStandardPaths가 돌려주는 시스템 경로를 우선 사용한다.
    """
    try:
        p=QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.PicturesLocation)
        if p: return Path(p)
    except Exception:
        pass
    return Path.home()/"Pictures"

ZOOM_MIN=1.0; ZOOM_MAX=10.0; ZOOM_STEP=0.3
HIGHLIGHT_RADIUS_DEFAULT=35
CLICK_RIPPLE_DURATION=500; CLICK_RIPPLE_MAX_RADIUS=40
PEN_WIDTH_DEFAULT=3; PEN_WIDTH_MIN=1; PEN_WIDTH_MAX=40
HIGHLIGHTER_WIDTH=22; HIGHLIGHTER_OPACITY=0.35; ERASER_R=25
LENS_R_DEFAULT=150; LENS_Z_DEFAULT=3.0
ACCENT=QColor("#FF6B35")

class ToolType(Enum):
    PEN=auto(); HIGHLIGHTER=auto(); ARROW=auto(); RECTANGLE=auto()
    ELLIPSE=auto(); LINE=auto(); TEXT=auto(); NUMBERING=auto(); ERASER=auto()
class HLMode(Enum):
    RING=auto(); SPOTLIGHT=auto(); CROSSHAIR=auto(); GLOW=auto()

@dataclass
class Ripple:
    x:float; y:float; t0:float; right:bool=False
    @property
    def prog(self): return min((time.time()-self.t0)*1000/CLICK_RIPPLE_DURATION,1.0)
    @property
    def alive(self): return self.prog<1.0

@dataclass
class Stroke:
    tool:ToolType; color:QColor; width:float; opacity:float=1.0
    pts:list=field(default_factory=list)
    p0:Optional[QPoint]=None; p1:Optional[QPoint]=None
    text:str=""; num:int=0

@dataclass
class Page:
    name:str="Page 1"; strokes:List[Stroke]=field(default_factory=list)

@dataclass
class Settings:
    zoom_step:float=ZOOM_STEP; zoom_max:float=ZOOM_MAX; zoom_border:bool=True
    lens_r:int=LENS_R_DEFAULT; lens_z:float=LENS_Z_DEFAULT
    hl_on:bool=True; hl_mode:str="ring"; hl_r:int=HIGHLIGHT_RADIUS_DEFAULT
    click_fx:bool=True; draw_color:str="#FF3333"; draw_width:int=PEN_WIDTH_DEFAULT
    freeze_dim:int=40; preset:str="lecture"; panel_x:int=-1; panel_y:int=-1
    def save(self):
        """UTF-8로 저장하되 임시 파일에 쓴 뒤 교체한다.

        저장 도중 앱이 죽어도 기존 설정 파일이 반쯤 잘린 채 남지 않는다.
        Windows 기본 인코딩(cp949)에 기대지 않도록 encoding을 명시한다.
        """
        CONFIG_DIR.mkdir(parents=True,exist_ok=True)
        tmp=CONFIG_FILE.with_name(CONFIG_FILE.name+".tmp")
        with open(tmp,'w',encoding="utf-8") as f:
            json.dump(asdict(self),f,indent=2,ensure_ascii=False)
        tmp.replace(CONFIG_FILE)
    @classmethod
    def load(cls):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE,encoding="utf-8") as f: d=json.load(f)
                return cls(**{k:v for k,v in d.items() if k in cls.__dataclass_fields__})
            except (OSError, ValueError, TypeError) as ex:
                # 깨진 설정을 지우지 않고 .bak으로 남긴 뒤 기본값으로 시작
                try: CONFIG_FILE.replace(CONFIG_FILE.with_name(CONFIG_FILE.name+".bak"))
                except OSError: pass
                print(f"  [settings] {CONFIG_FILE.name} 읽기 실패({ex}) — 기본값으로 시작 (.bak 보관)")
        return cls()

PRESETS={
    "lecture":      {"name":"Lecture",      "zoom_step":0.3,"zoom_max":6.0,"hl_mode":"ring",
                     "hl_r":35,"click_fx":True,"draw_width":3},
    "coding":       {"name":"Coding",       "zoom_step":0.5,"zoom_max":8.0,"hl_mode":"crosshair",
                     "hl_r":25,"click_fx":False,"draw_width":2},
    "presentation": {"name":"Presentation", "zoom_step":0.4,"zoom_max":5.0,"hl_mode":"spotlight",
                     "hl_r":50,"click_fx":True,"draw_width":4},
}

# ================================================================
#  OVERLAY
# ================================================================
class Overlay(QWidget):
    zoom_changed=pyqtSignal(float)
    mode_changed=pyqtSignal(str)
    tool_changed=pyqtSignal(str)
    freeze_changed=pyqtSignal(bool)
    page_changed=pyqtSignal(int,int)
    status=pyqtSignal(str)

    def __init__(self, s:Settings):
        super().__init__()
        self.s=s
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            |Qt.WindowType.WindowStaysOnTopHint
            |Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        scr=QApplication.primaryScreen().geometry()
        self.sw,self.sh=scr.width(),scr.height()
        self.setGeometry(scr)

        # Zoom
        self.zoom=1.0; self.zt=1.0; self.zv=0.0
        self.zc=QPointF(self.sw/2,self.sh/2); self.zcs=QPointF(self.zc)
        self._zpx=None; self._wz=False
        # Lens
        self.lens=False; self._lpx=None; self._lc=0
        # Highlight
        self.hl=s.hl_on; self.hlr=s.hl_r
        self.hlm=HLMode[s.hl_mode.upper()]; self.cur=QCursor.pos()
        # Click
        self.cfx=s.click_fx; self.ripples:List[Ripple]=[]
        # Draw
        self.draw=False; self.pages:List[Page]=[Page()]
        self.pi=0; self.cs:Optional[Stroke]=None
        self.dc=QColor(s.draw_color); self.dw=s.draw_width
        self.dt=ToolType.PEN; self._drw=False; self._ds=None
        self.nc=1; self.redo:List[Stroke]=[]
        # Text
        self.ti=False; self.tp=None; self.tb=""
        # Freeze
        self.fz=False; self.fpx=None
        # Marker (straight-line highlighter)
        self.marker=False; self._ms=None  # marker current stroke
        self._m_drw=False; self._m_ds=None
        self._marker_color="#FFFF00"; self._marker_width=HIGHLIGHTER_WIDTH; self._marker_opacity=HIGHLIGHTER_OPACITY
        # Pan
        self._pan=False; self._pp=QPoint()
        # Ctrl tracking (now Shift)
        self._ctrl=False
        self._shift_last_release=0.0  # for double-tap detection
        self._d_last_time=0.0  # for D double-tap detection
        self._g_last_time=0.0  # for G double-tap detection (lens off)
        self._u_last_time=0.0  # for U double-tap detection (marker off)
        self._f_last_time=0.0  # for F double-tap detection (screenshot)
        self._i_last_time=0.0  # for I double-tap detection (fullscreen capture)
        self._k_last_time=0.0  # for K double-tap detection (active window capture)
        # Timer
        self._t=QTimer(self); self._t.timeout.connect(self._tick); self._t.start(16)
        self._passthrough(True)

    @property
    def pg(self): return self.pages[self.pi]
    @property
    def zmd(self): return self.zoom>1.005
    @property
    def _active(self):
        return (self.zmd or self.fz or self.lens or self.hl or self.draw or self.marker
                or any(s for p in self.pages for s in p.strokes)
                or bool(self.ripples) or self.cs is not None or self._ms is not None)

    def _passthrough(self, on):
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, on)

    def _cap(self)->Optional[QPixmap]:
        scr=QApplication.primaryScreen()
        if not scr: return None
        self.setWindowOpacity(0.0); QApplication.processEvents()
        px=scr.grabWindow(0); self.setWindowOpacity(1.0); return px

    def _tick(self):
        dirty=False
        # Shift polling for zoom wheel
        try:
            mods=QApplication.queryKeyboardModifiers()
            cn=bool(mods&Qt.KeyboardModifier.ShiftModifier)
        except Exception: cn=False
        if cn!=self._ctrl:
            # Shift released → check double-tap for zoom reset
            if self._ctrl and not cn:
                now=time.time()
                if now-self._shift_last_release<0.35:
                    self.do_zoom_reset()
                    self.status.emit("Zoom reset (Shift x2)")
                self._shift_last_release=now
            self._ctrl=cn
            if not self.draw and not self.fz:
                self._passthrough(not cn and not self.zmd and not self.lens)

        # Spring zoom
        zd=self.zt-self.zoom
        if abs(zd)>0.003 or abs(self.zv)>0.003:
            self.zv=(self.zv+zd*0.18)*0.72; self.zoom+=self.zv
            if abs(zd)<0.003 and abs(self.zv)<0.003: self.zoom=self.zt; self.zv=0.0
            if self.zoom<1.005: self.zoom=1.0
            dirty=True
        # Zoom transitions
        zn=self.zmd
        if zn and not self._wz:
            self._zpx=self._cap(); self._passthrough(False)
        elif not zn and self._wz:
            self._zpx=None
            if not self.draw and not self.fz and not self.lens:
                self._passthrough(True)
        self._wz=zn
        # Cursor
        np=QCursor.pos()
        if np!=self.cur:
            self.cur=np
            if self.zmd:
                dx=np.x()-self.zcs.x(); dy=np.y()-self.zcs.y()
                self.zcs=QPointF(self.zcs.x()+dx*0.12,self.zcs.y()+dy*0.12)
                self.zc=self.zcs
            dirty=True
        # Ripples
        if self.ripples:
            self.ripples=[r for r in self.ripples if r.alive]; dirty=True
        # Lens - no repeated capture (prevents flicker)
        # Lens pixmap is captured once in do_lens() and reused
        if dirty and self._active: self.update()

    # --- Zoom ---
    def do_zoom_in(self, c=None):
        self.zt=min(self.zt+self.s.zoom_step,self.s.zoom_max)
        if c: self.zc=QPointF(c); self.zcs=QPointF(c)
        self.zoom_changed.emit(self.zt)
    def do_zoom_out(self, c=None):
        self.zt=max(self.zt-self.s.zoom_step,ZOOM_MIN)
        if c: self.zc=QPointF(c); self.zcs=QPointF(c)
        self.zoom_changed.emit(self.zt)
    def do_zoom_reset(self):
        self.zt=1.0; self.zv=0.0; self.zoom_changed.emit(1.0)
    def do_zoom_to(self, lv):
        self.zt=max(ZOOM_MIN,min(lv,self.s.zoom_max)); self.zoom_changed.emit(self.zt)

    # --- Freeze ---
    def _save_capture(self, px, prefix: str, label: str):
        """캡처 PNG를 사진 폴더에 저장하고 결과를 상태줄에 남긴다.

        저장 실패(QPixmap.save가 False를 돌려주거나 권한이 없는 경우)를
        조용히 삼키지 않고 상태줄에 보이게 한다.
        """
        try:
            pics=pictures_dir(); pics.mkdir(parents=True,exist_ok=True)
            ts=datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            fp=pics/f"{prefix}_{ts}.png"
            if not px.save(str(fp),"PNG"):
                raise OSError("PNG 저장 실패")
            self.status.emit(f"{label}: {fp.name}")
            return fp
        except Exception as ex:
            self.status.emit(f"{label} 실패: {ex}")
            return None

    def do_freeze(self):
        if self.fz: self.fz=False; self.fpx=None
        else: self.fpx=self._cap(); self.fz=True
        self._passthrough(not self.fz and not self.draw and not self.marker and not self.zmd and not self.lens)
        self.freeze_changed.emit(self.fz)
        self.status.emit("FROZEN" if self.fz else "Unfrozen"); self.update()

    def do_f_press(self):
        """F key: single=freeze, double-tap=screenshot to Pictures"""
        now=time.time()
        if now-self._f_last_time<0.35:
            # Double tap → screenshot
            self._f_last_time=0.0
            px=self._cap()
            if px: self._save_capture(px, "eduzoom", "Saved")
        else:
            self._f_last_time=now
            self.do_freeze()

    def do_i_press(self):
        """I key: double-tap = fullscreen capture to Pictures"""
        now=time.time()
        if now-self._i_last_time<0.35:
            self._i_last_time=0.0
            scr=QApplication.primaryScreen()
            if scr:
                self.setWindowOpacity(0.0); QApplication.processEvents()
                time.sleep(0.02)
                px=scr.grabWindow(0)
                self.setWindowOpacity(1.0)
                if px: self._save_capture(px, "eduzoom_full", "Full capture")
        else:
            self._i_last_time=now

    def do_k_press(self):
        """K key: double-tap = active window capture to Pictures"""
        now=time.time()
        if now-self._k_last_time<0.35:
            self._k_last_time=0.0
            try:
                user32=ctypes.windll.user32
                hwnd=user32.GetForegroundWindow()
                if hwnd:
                    rect=ctypes.wintypes.RECT()
                    user32.GetWindowRect(hwnd,ctypes.byref(rect))
                    x,y=rect.left,rect.top
                    w,h=rect.right-rect.left,rect.bottom-rect.top
                    if w>0 and h>0:
                        scr=QApplication.primaryScreen()
                        if scr:
                            self.setWindowOpacity(0.0); QApplication.processEvents()
                            time.sleep(0.02)
                            px=scr.grabWindow(0,x,y,w,h)
                            self.setWindowOpacity(1.0)
                            if px and self._save_capture(px, "eduzoom_win", "Window capture"):
                                return
                self.setWindowOpacity(1.0)
                self.status.emit("Capture failed")
            except Exception as ex:
                self.setWindowOpacity(1.0)
                self.status.emit(f"Capture error: {ex}")
        else:
            self._k_last_time=now

    # --- Marker (straight-line highlighter) ---
    def do_marker(self, on=None):
        if on is None: on=not self.marker
        self.marker=on
        self._passthrough(not on and not self.draw and not self.fz and not self.zmd and not self.lens)
        if on:
            self.setFocus()
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            if not self.draw: self.setCursor(Qt.CursorShape.ArrowCursor)
            self._ms=None; self._m_drw=False
        self.status.emit("Marker ON" if on else "Marker OFF"); self.update()

    def do_u_press(self):
        """U key: single=marker on, double-tap=marker off"""
        now=time.time()
        if self.marker and now-self._u_last_time<0.35:
            self.do_marker(False)
            self._u_last_time=0.0
        elif not self.marker:
            self.do_marker(True)
            self._u_last_time=now
        else:
            self._u_last_time=now

    # --- Lens ---
    def do_lens(self):
        self.lens=not self.lens
        if self.lens: self._lpx=self._cap()
        else: self._lpx=None
        self._passthrough(not self.lens and not self.draw and not self.fz and not self.zmd)
        self.status.emit("Lens ON" if self.lens else "Lens OFF"); self.update()

    def do_g_press(self):
        """G key: single=lens on, double-tap=lens off"""
        now=time.time()
        if self.lens and now-self._g_last_time<0.35:
            # Double tap while lens on → turn off
            self.do_lens()
            self._g_last_time=0.0
        elif not self.lens:
            # Single tap while lens off → turn on
            self.do_lens()
            self._g_last_time=now
        else:
            self._g_last_time=now

    # --- Draw ---
    def do_draw(self, on=None):
        if on is None: on=not self.draw
        self.draw=on
        if not on: self.ti=False
        self._passthrough(not on and not self.fz and not self.zmd and not self.lens)
        if on:
            self.setFocus()  # CRITICAL: give overlay focus for mouse events
            self._set_cursor()
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        self.mode_changed.emit("draw" if on else "zoom")
        self.status.emit("Draw ON" if on else "Draw OFF"); self.update()

    def do_tool(self, t):
        self.dt=t; self._set_cursor(); self.tool_changed.emit(t.name.lower())
    def _set_cursor(self):
        if self.dt==ToolType.ERASER: self.setCursor(Qt.CursorShape.PointingHandCursor)
        elif self.dt==ToolType.TEXT: self.setCursor(Qt.CursorShape.IBeamCursor)
        else: self.setCursor(Qt.CursorShape.CrossCursor)

    def do_hl(self):
        self.hl=not self.hl; self.status.emit("Highlight ON" if self.hl else "Highlight OFF"); self.update()
    def do_hl_cycle(self):
        ms=list(HLMode); i=ms.index(self.hlm); self.hlm=ms[(i+1)%len(ms)]
        self.status.emit(f"Highlight: {self.hlm.name}"); self.update()

    def do_undo(self):
        if self.pg.strokes:
            s=self.pg.strokes.pop(); self.redo.append(s)
            if s.tool==ToolType.NUMBERING: self.nc=max(1,self.nc-1)
            self.update()
    def do_redo(self):
        if self.redo:
            s=self.redo.pop(); self.pg.strokes.append(s)
            if s.tool==ToolType.NUMBERING: self.nc+=1
            self.update()
    def do_clear(self):
        self.pg.strokes.clear(); self.redo.clear(); self.nc=1
        self.status.emit("Page cleared"); self.update()
    def do_clear_all(self):
        for p in self.pages: p.strokes.clear()
        self.redo.clear(); self.nc=1
        self.status.emit("All cleared"); self.update()

    # Pages
    def do_add_page(self):
        self.pages.append(Page(name=f"Page {len(self.pages)+1}"))
        self.pi=len(self.pages)-1; self.nc=1
        self.page_changed.emit(self.pi,len(self.pages)); self.update()
    def do_next_page(self):
        if self.pi<len(self.pages)-1: self.pi+=1
        else: self.do_add_page(); return
        self.page_changed.emit(self.pi,len(self.pages)); self.update()
    def do_prev_page(self):
        if self.pi>0: self.pi-=1
        self.page_changed.emit(self.pi,len(self.pages)); self.update()

    def do_reset(self):
        self.do_zoom_reset(); self.do_clear_all()
        if self.fz: self.do_freeze()
        if self.lens: self.do_lens()
        if self.draw: self.do_draw(False)
        if self.marker: self.do_marker(False)
        self.hl=True; self.nc=1; self.status.emit("All reset")

    def do_d_press(self):
        """D key: single=draw toggle, double-tap=clear drawings"""
        now=time.time()
        if now-self._d_last_time<0.35:
            # Double tap → clear
            self.do_clear()
            self._d_last_time=0.0  # prevent triple-tap
        else:
            self._d_last_time=now
            self.do_draw()

    def do_esc(self):
        if self.fz: self.do_freeze()
        elif self.marker: self.do_marker(False)
        elif self.draw: self.do_draw(False)
        elif self.lens: self.do_lens()
        elif self.zmd: self.do_zoom_reset()

    # --- Mouse Events ---
    def wheelEvent(self, e):
        if e.modifiers()&Qt.KeyboardModifier.ShiftModifier:
            d=e.angleDelta().y(); p=e.position().toPoint()
            if d>0: self.do_zoom_in(p)
            elif d<0: self.do_zoom_out(p)
            e.accept()
        elif self.draw and e.modifiers()&Qt.KeyboardModifier.AltModifier:
            if e.angleDelta().y()>0: self.dw=min(self.dw+1,PEN_WIDTH_MAX)
            else: self.dw=max(self.dw-1,PEN_WIDTH_MIN)
            e.accept()
        else: e.ignore()

    def mousePressEvent(self, e):
        p=e.position().toPoint()
        if self.cfx and not self.draw and not self.marker:
            self.ripples.append(Ripple(p.x(),p.y(),time.time(),e.button()==Qt.MouseButton.RightButton))
        # Marker mode - straight line highlighter
        if self.marker and e.button()==Qt.MouseButton.LeftButton:
            self._m_drw=True; self._m_ds=p
            self._ms=Stroke(ToolType.LINE,QColor(self._marker_color),self._marker_width,self._marker_opacity)
            self._ms.p0=p; self._ms.p1=p
            e.accept(); return
        if self.draw and e.button()==Qt.MouseButton.LeftButton:
            self._drw=True; self._ds=p; self.redo.clear()
            if self.dt==ToolType.ERASER: self._erase(p)
            elif self.dt==ToolType.TEXT:
                self.ti=True; self.tp=p; self.tb=""
            elif self.dt==ToolType.NUMBERING:
                s=Stroke(ToolType.NUMBERING,QColor(self.dc),self.dw,num=self.nc)
                s.p0=p; self.pg.strokes.append(s); self.nc+=1; self._drw=False; self.update()
            else:
                op=HIGHLIGHTER_OPACITY if self.dt==ToolType.HIGHLIGHTER else 1.0
                w=HIGHLIGHTER_WIDTH if self.dt==ToolType.HIGHLIGHTER else self.dw
                self.cs=Stroke(self.dt,QColor(self.dc),w,op)
                self.cs.pts.append(p); self.cs.p0=p; self.cs.p1=p
            e.accept(); return
        if e.button()==Qt.MouseButton.MiddleButton and self.zmd:
            self._pan=True; self._pp=p; self.setCursor(Qt.CursorShape.ClosedHandCursor)
            e.accept(); return
        e.ignore()

    def mouseMoveEvent(self, e):
        p=e.position().toPoint()
        if self._m_drw and self._ms:
            self._ms.p0=self._m_ds; self._ms.p1=p; self.update()
        elif self._drw and self.cs:
            if self.dt in(ToolType.PEN,ToolType.HIGHLIGHTER): self.cs.pts.append(p)
            elif self.dt==ToolType.ERASER: self._erase(p)
            else: self.cs.p0=self._ds; self.cs.p1=p
            self.update()
        elif self._pan:
            d=p-self._pp; self.zcs-=QPointF(d)/self.zoom; self.zc=self.zcs
            self._pp=p; self.update()

    def mouseReleaseEvent(self, e):
        if self._m_drw and self._ms:
            self._ms.p0=self._m_ds; self._ms.p1=e.position().toPoint()
            self.pg.strokes.append(self._ms); self._ms=None; self._m_drw=False; self.update()
        if self._drw and self.cs:
            if self.dt not in(ToolType.PEN,ToolType.HIGHLIGHTER):
                self.cs.p0=self._ds; self.cs.p1=e.position().toPoint()
            self.pg.strokes.append(self.cs); self.cs=None; self._drw=False; self.update()
        if self._pan: self._pan=False; self._set_cursor() if self.draw else self.setCursor(Qt.CursorShape.ArrowCursor)

    def keyPressEvent(self, e):
        """Only used for text input mode (when overlay has focus in draw mode)."""
        if self.ti:
            k=e.key()
            if k in(Qt.Key.Key_Return,Qt.Key.Key_Enter):
                if self.tb.strip():
                    s=Stroke(ToolType.TEXT,QColor(self.dc),self.dw,text=self.tb)
                    s.p0=self.tp; self.pg.strokes.append(s)
                self.ti=False; self.tb=""; self.update(); e.accept(); return
            elif k==Qt.Key.Key_Escape:
                self.ti=False; self.tb=""; self.update(); e.accept(); return
            elif k==Qt.Key.Key_Backspace:
                self.tb=self.tb[:-1]; self.update(); e.accept(); return
            else:
                t=e.text()
                if t and t.isprintable(): self.tb+=t; self.update(); e.accept(); return
        e.ignore()

    def _erase(self, pos):
        rm=[]
        for s in self.pg.strokes:
            hit=False
            for pt in s.pts:
                if (QPointF(pt)-QPointF(pos)).manhattanLength()<ERASER_R: hit=True; break
            if not hit and s.p0:
                if (QPointF(s.p0)-QPointF(pos)).manhattanLength()<ERASER_R: hit=True
            if hit: rm.append(s)
        for x in rm: self.pg.strokes.remove(x)

    # ============================================================
    #  PAINTING
    # ============================================================
    def paintEvent(self, e):
        if not self._active: return
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        if self.fz and self.fpx:
            p.drawPixmap(0,0,self.fpx)
            p.fillRect(QRectF(0,0,self.sw,self.sh),QColor(0,0,0,self.s.freeze_dim))
            self._badge(p,(self.sw-240)/2,self.sh-60,240,30,"FROZEN - Press F or Esc",QColor(239,68,68,210))
        elif self.zmd and self._zpx:
            z=self.zoom; cx,cy=self.zc.x(),self.zc.y()
            vw,vh=self.sw/z,self.sh/z
            sx=max(0,min(cx-vw/2,self.sw-vw)); sy=max(0,min(cy-vh/2,self.sh-vh))
            p.drawPixmap(QRectF(0,0,self.sw,self.sh),self._zpx,QRectF(sx,sy,vw,vh))
            if self.s.zoom_border:
                c=QColor(ACCENT); c.setAlpha(180)
                p.setPen(QPen(c,3)); p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(QRectF(3,3,self.sw-6,self.sh-6))
                self._badge(p,3,3,65,22,f"x{self.zoom:.1f}",QColor(c.red(),c.green(),c.blue(),220))

        if self.lens and self._lpx:
            pos=self.cur; r=self.s.lens_r; z=self.s.lens_z; sr=r/z
            clip=QPainterPath(); clip.addEllipse(QPointF(pos),r,r)
            p.setClipPath(clip)
            p.drawPixmap(QRectF(pos.x()-r,pos.y()-r,r*2,r*2),
                         self._lpx,QRectF(pos.x()-sr,pos.y()-sr,sr*2,sr*2))
            p.setClipping(False)
            g=QConicalGradient(QPointF(pos),0)
            g.setColorAt(0,QColor(255,107,53,200)); g.setColorAt(0.33,QColor(59,130,246,200))
            g.setColorAt(0.66,QColor(16,185,129,200)); g.setColorAt(1.0,QColor(255,107,53,200))
            p.setPen(QPen(QBrush(g),3)); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(pos),r,r)

        # Strokes
        for pg in self.pages:
            for s in pg.strokes: self._draw_s(p,s)
        if self.cs: self._draw_s(p,self.cs)
        if self._ms: self._draw_s(p,self._ms)

        # Text input
        if self.ti and self.tp:
            f=QFont("Segoe UI",max(12,self.dw*4)); p.setFont(f); fm=p.fontMetrics()
            disp=self.tb+"|"; tr=fm.boundingRect(disp)
            bg=QRectF(self.tp.x()-4,self.tp.y()-fm.ascent()-4,max(tr.width()+16,100),tr.height()+8)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0,0,0,140)); p.drawRoundedRect(bg,4,4)
            p.setPen(QPen(self.dc,1.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(bg,4,4)
            p.setPen(self.dc); p.drawText(QPointF(self.tp),disp)

        # Ripples
        for r in self.ripples:
            pr=r.prog; ep=1-(1-pr)**3; rad=CLICK_RIPPLE_MAX_RADIUS*ep; al=int(200*(1-pr))
            c=QColor(53,153,255,al) if r.right else QColor(255,107,53,al)
            p.setPen(QPen(c,max(1,3*(1-pr)))); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(r.x,r.y),rad,rad)

        # Highlight
        if self.hl:
            pos=self.cur; r=self.hlr; m=self.hlm
            if m==HLMode.RING:
                g=QRadialGradient(QPointF(pos),r*1.6)
                g.setColorAt(0,QColor(255,220,60,0)); g.setColorAt(0.55,QColor(255,220,60,0))
                g.setColorAt(0.7,QColor(255,220,60,50)); g.setColorAt(0.85,QColor(255,200,40,70))
                g.setColorAt(1.0,QColor(255,180,30,0))
                p.setBrush(QBrush(g)); p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(pos),r*1.6,r*1.6)
                p.setPen(QPen(QColor(255,210,50,160),2)); p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(pos),r,r)
            elif m==HLMode.SPOTLIGHT:
                mask=QPainterPath(); mask.addRect(QRectF(0,0,self.sw,self.sh))
                sp=QPainterPath(); sp.addEllipse(QPointF(pos),r*2.5,r*2.5)
                p.fillPath(mask.subtracted(sp),QColor(0,0,0,130))
            elif m==HLMode.CROSSHAIR:
                pen=QPen(QColor(255,80,80,140),1,Qt.PenStyle.DashLine); p.setPen(pen)
                px,py=int(pos.x()),int(pos.y())
                p.drawLine(QPoint(px,0),QPoint(px,self.sh))
                p.drawLine(QPoint(0,py),QPoint(self.sw,py))
                p.setPen(QPen(QColor(255,80,80,200),2))
                p.drawLine(QPoint(px-20,py),QPoint(px-8,py))
                p.drawLine(QPoint(px+8,py),QPoint(px+20,py))
                p.drawLine(QPoint(px,py-20),QPoint(px,py-8))
                p.drawLine(QPoint(px,py+8),QPoint(px,py+20))
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255,80,80,220))
                p.drawEllipse(QPointF(pos),3,3)
            elif m==HLMode.GLOW:
                g=QRadialGradient(QPointF(pos),r*2)
                g.setColorAt(0,QColor(100,200,255,40)); g.setColorAt(0.4,QColor(100,200,255,25))
                g.setColorAt(1.0,QColor(100,200,255,0))
                p.setBrush(QBrush(g)); p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(pos),r*2,r*2)

        # HUD
        y=16
        if self.zmd: self._badge(p,16,y,65,28,f"x{self.zoom:.1f}",QColor(255,107,53,200)); y+=34
        if self.draw:
            nm={ToolType.PEN:"Pen",ToolType.HIGHLIGHTER:"HL",ToolType.ARROW:"Arrow",
                ToolType.RECTANGLE:"Rect",ToolType.ELLIPSE:"Ellipse",ToolType.LINE:"Line",
                ToolType.TEXT:"Text",ToolType.NUMBERING:"Num",ToolType.ERASER:"Eraser"}
            txt=f"DRAW: {nm.get(self.dt,'')} [{self.dw}px]"
            self._badge(p,16,y,len(txt)*7+20,28,txt,QColor(59,130,246,200)); y+=34
        if self.lens: self._badge(p,16,y,85,28,f"Lens x{self.s.lens_z:.1f}",QColor(16,185,129,200)); y+=34
        if self.marker: self._badge(p,16,y,100,28,"MARKER (U)",QColor(255,255,0,180)); y+=34
        if len(self.pages)>1: self._badge(p,16,y,75,28,f"Pg {self.pi+1}/{len(self.pages)}",QColor(245,158,11,200))
        p.end()

    def _draw_s(self, p, s):
        p.setOpacity(s.opacity)
        pen=QPen(s.color,s.width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        if s.tool in(ToolType.PEN,ToolType.HIGHLIGHTER):
            if len(s.pts)>1:
                path=QPainterPath(); path.moveTo(QPointF(s.pts[0]))
                for i in range(1,len(s.pts)):
                    if i<len(s.pts)-1:
                        mid=QPointF((s.pts[i].x()+s.pts[i+1].x())/2,(s.pts[i].y()+s.pts[i+1].y())/2)
                        path.quadTo(QPointF(s.pts[i]),mid)
                    else: path.lineTo(QPointF(s.pts[i]))
                p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
            elif len(s.pts)==1: p.drawPoint(QPointF(s.pts[0]))
        elif s.tool==ToolType.LINE:
            if s.p0 and s.p1: p.drawLine(QPointF(s.p0),QPointF(s.p1))
        elif s.tool==ToolType.ARROW:
            if s.p0 and s.p1:
                st,en=QPointF(s.p0),QPointF(s.p1); p.drawLine(st,en)
                ang=math.atan2(en.y()-st.y(),en.x()-st.x()); sz=max(14,s.width*3.5)
                q1=QPointF(en.x()-sz*math.cos(ang-math.pi/6),en.y()-sz*math.sin(ang-math.pi/6))
                q2=QPointF(en.x()-sz*math.cos(ang+math.pi/6),en.y()-sz*math.sin(ang+math.pi/6))
                ap=QPainterPath(); ap.moveTo(en); ap.lineTo(q1); ap.lineTo(q2); ap.closeSubpath()
                p.setBrush(QBrush(s.color)); p.drawPath(ap)
        elif s.tool==ToolType.RECTANGLE:
            if s.p0 and s.p1: p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(QRectF(QPointF(s.p0),QPointF(s.p1)).normalized())
        elif s.tool==ToolType.ELLIPSE:
            if s.p0 and s.p1: p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QRectF(QPointF(s.p0),QPointF(s.p1)).normalized())
        elif s.tool==ToolType.TEXT:
            if s.p0 and s.text:
                p.setFont(QFont("Segoe UI",max(12,s.width*4))); p.setPen(s.color); p.drawText(QPointF(s.p0),s.text)
        elif s.tool==ToolType.NUMBERING:
            if s.p0:
                cx,cy=s.p0.x(),s.p0.y(); r=max(14,s.width*3)
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(s.color); p.drawEllipse(QPointF(cx,cy),r,r)
                p.setPen(QColor(255,255,255)); p.setFont(QFont("Segoe UI",int(r*0.9),QFont.Weight.Bold))
                p.drawText(QRectF(cx-r,cy-r,r*2,r*2),Qt.AlignmentFlag.AlignCenter,str(s.num))
        p.setOpacity(1.0)

    def _badge(self, p, x, y, w, h, text, bg):
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(bg); p.drawRoundedRect(QRectF(x,y,w,h),5,5)
        p.setPen(QColor(255,255,255)); p.setFont(QFont("Segoe UI",10,QFont.Weight.DemiBold))
        p.drawText(QRectF(x,y,w,h),Qt.AlignmentFlag.AlignCenter,text)


# ================================================================
#  PANEL (with QShortcuts for ALL keyboard shortcuts)
# ================================================================
class Panel(QWidget):
    def __init__(self, ov:Overlay, s:Settings):
        super().__init__()
        self.ov=ov; self.s=s; self.dragging=False; self.drag_pos=QPoint()
        self._minimized=False; self._restore_pos=None
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(340)
        self._build(); self._connect(); self._register_shortcuts()

    def _register_shortcuts(self):
        """Register ALL keyboard shortcuts on this panel window.
        This works because the panel is a normal window that can receive focus,
        unlike the overlay which has WA_TransparentForMouseEvents."""
        def sc(key, fn):
            s=QShortcut(QKeySequence(key),self); s.activated.connect(fn)
            s.setContext(Qt.ShortcutContext.ApplicationShortcut)
            return s

        # Core toggles
        sc("D", self.ov.do_d_press)          # Draw toggle / double-tap clear
        sc("Z", lambda: self.ov.do_zoom_in(QCursor.pos()))  # Zoom in
        sc("X", lambda: self.ov.do_zoom_out(QCursor.pos()))  # Zoom out
        sc("H", self.ov.do_hl)            # Highlight toggle
        sc("F", self.ov.do_f_press)       # Freeze / double-tap screenshot
        sc("U", self.ov.do_u_press)       # Marker on / double-tap off
        sc("G", self.ov.do_g_press)       # Lens on / double-tap off
        sc("I", self.ov.do_i_press)       # double-tap fullscreen capture
        sc("K", self.ov.do_k_press)       # double-tap active window capture
        sc("Escape", self.ov.do_esc)      # Esc cascade
        sc("Ctrl+X", self._quit)              # Quit app

        # Presets
        sc("L", lambda: self._preset("lecture"))       # Lecture mode
        sc("C", lambda: self._preset("coding"))        # Coding mode
        sc("P", lambda: self._preset("presentation"))  # Presentation mode

        # Undo/Redo
        sc("Ctrl+Z", self.ov.do_undo)
        sc("Ctrl+Shift+Z", self.ov.do_redo)
        sc("Ctrl+Y", self.ov.do_redo)

        # Clear
        sc("Delete", self.ov.do_clear)

        # Tools (1-8, E)
        sc("1", lambda: self.ov.do_tool(ToolType.PEN))
        sc("2", lambda: self.ov.do_tool(ToolType.HIGHLIGHTER))
        sc("3", lambda: self.ov.do_tool(ToolType.ARROW))
        sc("4", lambda: self.ov.do_tool(ToolType.RECTANGLE))
        sc("5", lambda: self.ov.do_tool(ToolType.ELLIPSE))
        sc("6", lambda: self.ov.do_tool(ToolType.LINE))
        sc("7", lambda: self.ov.do_tool(ToolType.TEXT))
        sc("8", lambda: self.ov.do_tool(ToolType.NUMBERING))
        sc("E", lambda: self.ov.do_tool(ToolType.ERASER))

        # Colors
        sc("R", lambda: setattr(self.ov,'dc',QColor("#FF3333")))
        sc("B", lambda: setattr(self.ov,'dc',QColor("#3399FF")))
        sc("W", lambda: setattr(self.ov,'dc',QColor("#FFFFFF")))
        sc("Y", lambda: setattr(self.ov,'dc',QColor("#FFFF33")))
        sc("O", lambda: setattr(self.ov,'dc',QColor("#FF6B35")))

        # Width
        sc("+", lambda: setattr(self.ov,'dw',min(self.ov.dw+1,PEN_WIDTH_MAX)))
        sc("=", lambda: setattr(self.ov,'dw',min(self.ov.dw+1,PEN_WIDTH_MAX)))
        sc("-", lambda: setattr(self.ov,'dw',max(self.ov.dw-1,PEN_WIDTH_MIN)))

        # Pages
        sc("PgDown", self.ov.do_next_page)
        sc("PgUp", self.ov.do_prev_page)

        # HL cycle
        sc("Tab", self.ov.do_hl_cycle)

    def _build(self):
        self.setStyleSheet("""
            QFrame#p{background:rgba(15,23,42,245);border:1px solid rgba(71,85,105,150);border-radius:14px;}
            QLabel{color:#F1F5F9;font-family:'Segoe UI';}
            QLabel#h{font-size:10px;color:#64748B;letter-spacing:2px;font-weight:bold;padding-top:4px;}
            QPushButton{background:rgba(255,255,255,8);color:#F1F5F9;border:1px solid rgba(255,255,255,12);
                border-radius:7px;padding:7px 12px;font-family:'Segoe UI';font-size:12px;}
            QPushButton:hover{background:rgba(255,107,53,40);border-color:rgba(255,107,53,120);}
            QPushButton:checked{background:rgba(255,107,53,100);border-color:#FF6B35;color:white;}
            QPushButton#r{background:rgba(239,68,68,20);border-color:rgba(239,68,68,60);color:#FCA5A5;}
            QPushButton#r:hover{background:rgba(239,68,68,60);border-color:#EF4444;}
            QPushButton#quit{background:rgba(239,68,68,40);border-color:rgba(239,68,68,100);
                color:#FCA5A5;font-weight:bold;padding:10px;font-size:13px;}
            QPushButton#quit:hover{background:rgba(239,68,68,80);border-color:#EF4444;color:white;}
            QSlider::groove:horizontal{background:rgba(255,255,255,15);height:4px;border-radius:2px;}
            QSlider::handle:horizontal{background:#FF6B35;width:16px;height:16px;margin:-6px 0;border-radius:8px;}
            QSlider::sub-page:horizontal{background:qlineargradient(x1:0,x2:1,stop:0 #FF6B35,stop:1 #F59E0B);border-radius:2px;}
            QCheckBox{color:#F1F5F9;font-family:'Segoe UI';spacing:8px;}
            QCheckBox::indicator{width:18px;height:18px;border-radius:4px;border:2px solid #475569;background:rgba(255,255,255,5);}
            QCheckBox::indicator:checked{background:#FF6B35;border-color:#FF6B35;}
            QTabWidget::pane{border:none;background:transparent;}
            QTabBar::tab{background:rgba(255,255,255,5);color:#94A3B8;border:none;padding:8px 14px;
                font-family:'Segoe UI';font-size:11px;border-bottom:2px solid transparent;}
            QTabBar::tab:selected{color:#FF6B35;border-bottom:2px solid #FF6B35;background:rgba(255,107,53,15);}
            QTabBar::tab:hover{color:#F1F5F9;background:rgba(255,255,255,8);}
        """)
        fr=QFrame(self); fr.setObjectName("p")
        lo=QVBoxLayout(fr); lo.setContentsMargins(16,12,16,16); lo.setSpacing(8)

        # Title
        tb=QHBoxLayout()
        tl=QLabel(f"EduZoom v{APP_VERSION}"); tl.setStyleSheet("font-size:14px;font-weight:bold;color:#FF6B35;")
        btn_ss="QPushButton{background:transparent;border:none;color:#64748B;font-family:'Segoe UI';font-size:14px;padding:2px 6px;}QPushButton:hover{color:#F1F5F9;background:rgba(255,255,255,10);border-radius:4px;}"
        mnb=QPushButton("\u2013"); mnb.setFixedSize(28,24); mnb.setStyleSheet(btn_ss)  # minimize
        mnb.setToolTip("Minimize to tray"); mnb.clicked.connect(self._minimize)
        mxb=QPushButton("\u25A1"); mxb.setFixedSize(28,24); mxb.setStyleSheet(btn_ss)  # maximize
        mxb.setToolTip("Toggle fullscreen"); mxb.clicked.connect(self._toggle_max)
        xb=QPushButton("\u2715"); xb.setFixedSize(28,24)
        xb.setStyleSheet("QPushButton{background:transparent;border:none;color:#64748B;font-family:'Segoe UI';font-size:14px;padding:2px 6px;}QPushButton:hover{color:#EF4444;background:rgba(239,68,68,20);border-radius:4px;}")
        xb.setToolTip("Close (minimize to tray)"); xb.clicked.connect(self._minimize)
        self._mxb=mxb; self._maximized=False
        tb.addWidget(tl); tb.addStretch(); tb.addWidget(mnb); tb.addWidget(mxb); tb.addWidget(xb)
        lo.addLayout(tb)

        # Status
        self.stl=QLabel("Ready")
        self.stl.setStyleSheet("font-size:10px;color:#94A3B8;background:rgba(255,255,255,5);padding:4px 8px;border-radius:4px;")
        lo.addWidget(self.stl)

        # Presets
        pr=QHBoxLayout(); self.pb={}
        for k,v in PRESETS.items():
            b=QPushButton(v["name"]); b.setCheckable(True); b.setChecked(k==self.s.preset)
            b.clicked.connect(lambda checked,kk=k: self._preset(kk)); self.pb[k]=b; pr.addWidget(b)
        lo.addLayout(pr)

        # Tabs
        tabs=QTabWidget()
        tabs.addTab(self._zt(),"Zoom"); tabs.addTab(self._ht(),"Highlight")
        tabs.addTab(self._dt(),"Draw"); tabs.addTab(self._mt(),"Marker"); tabs.addTab(self._tt(),"Tools")
        lo.addWidget(tabs)

        # Shortcuts help
        sl=QLabel("Shift+Wheel:Zoom | Shift x2:Reset | Z/X:Zoom In/Out\n"
                   "D:Draw (Dx2:Clear) | U:Marker (Ux2:Off) | H:HL\n"
                   "F:Freeze (Fx2:Screenshot) | G:Lens (Gx2:Off)\n"
                   "Ix2:Full Capture | Kx2:Window Capture\n"
                   "L:Lecture | C:Coding | P:Present | Ctrl+X:Quit")
        sl.setStyleSheet("font-size:9px;color:#475569;"); sl.setWordWrap(True); lo.addWidget(sl)

        # Quit
        qb=QPushButton(f"Quit {APP_NAME}"); qb.setObjectName("quit")
        qb.clicked.connect(self._quit); lo.addWidget(qb)

        al=QLabel(f"by {APP_AUTHOR}"); al.setStyleSheet("font-size:9px;color:#334155;")
        al.setAlignment(Qt.AlignmentFlag.AlignRight); lo.addWidget(al)

        ml=QVBoxLayout(self); ml.setContentsMargins(0,0,0,0); ml.addWidget(fr)

    def _sep(self):
        s=QFrame(); s.setFrameShape(QFrame.Shape.HLine)
        s.setStyleSheet("background:rgba(255,255,255,8);"); s.setFixedHeight(1); return s
    def _hdr(self,t): l=QLabel(t); l.setObjectName("h"); return l

    def _zt(self):
        w=QWidget(); lo=QVBoxLayout(w); lo.setContentsMargins(4,8,4,4); lo.setSpacing(8)
        r=QHBoxLayout()
        self.zl=QLabel("1.0x"); self.zl.setStyleSheet("font-size:22px;font-weight:bold;min-width:55px;")
        self.zs=QSlider(Qt.Orientation.Horizontal); self.zs.setRange(100,int(self.s.zoom_max*100))
        self.zs.setValue(100)
        rb=QPushButton("Reset"); rb.setFixedWidth(50); rb.clicked.connect(self.ov.do_zoom_reset)
        r.addWidget(self.zl); r.addWidget(self.zs,1); r.addWidget(rb); lo.addLayout(r)
        self.zbc=QCheckBox("Zoom border"); self.zbc.setChecked(self.s.zoom_border)
        self.zbc.toggled.connect(lambda v: setattr(self.s,'zoom_border',v)); lo.addWidget(self.zbc)
        lo.addWidget(self._hdr("LENS"))
        lb=QPushButton("Lens (G)"); lb.clicked.connect(self.ov.do_lens); lo.addWidget(lb)
        lr=QHBoxLayout(); lr.addWidget(QLabel("Size:"))
        self.lss=QSlider(Qt.Orientation.Horizontal); self.lss.setRange(80,300); self.lss.setValue(self.s.lens_r)
        self.lss.valueChanged.connect(lambda v: setattr(self.s,'lens_r',v)); lr.addWidget(self.lss,1)
        lr.addWidget(QLabel("Mag:"))
        self.lzs=QSlider(Qt.Orientation.Horizontal); self.lzs.setRange(150,800); self.lzs.setValue(int(self.s.lens_z*100))
        self.lzs.valueChanged.connect(lambda v: setattr(self.s,'lens_z',v/100)); lr.addWidget(self.lzs,1)
        lo.addLayout(lr)
        lo.addWidget(self._hdr("FREEZE"))
        fb=QPushButton("Freeze (F)"); fb.clicked.connect(self.ov.do_freeze); lo.addWidget(fb)
        lo.addStretch(); return w

    def _ht(self):
        w=QWidget(); lo=QVBoxLayout(w); lo.setContentsMargins(4,8,4,4); lo.setSpacing(8)
        self.hlc=QCheckBox("Enable highlight"); self.hlc.setChecked(self.s.hl_on)
        self.hlc.toggled.connect(lambda v: setattr(self.ov,'hl',v)); lo.addWidget(self.hlc)
        lo.addWidget(self._hdr("MODE"))
        mr=QHBoxLayout(); self.hb={}
        for nm,m in [("Ring",HLMode.RING),("Spot",HLMode.SPOTLIGHT),("Cross",HLMode.CROSSHAIR),("Glow",HLMode.GLOW)]:
            b=QPushButton(nm); b.setCheckable(True); b.setChecked(m==self.ov.hlm)
            b.clicked.connect(lambda _,mm=m: self._shl(mm)); self.hb[m]=b; mr.addWidget(b)
        lo.addLayout(mr)
        sr=QHBoxLayout(); sr.addWidget(QLabel("Size:"))
        self.hss=QSlider(Qt.Orientation.Horizontal); self.hss.setRange(15,120); self.hss.setValue(self.s.hl_r)
        self.hss.valueChanged.connect(lambda v: setattr(self.ov,'hlr',v)); sr.addWidget(self.hss,1)
        lo.addLayout(sr)
        lo.addWidget(self._sep()); lo.addWidget(self._hdr("CLICK EFFECTS"))
        self.cfc=QCheckBox("Click ripple"); self.cfc.setChecked(self.s.click_fx)
        self.cfc.toggled.connect(lambda v: setattr(self.ov,'cfx',v)); lo.addWidget(self.cfc)
        lo.addStretch(); return w

    def _dt(self):
        w=QWidget(); lo=QVBoxLayout(w); lo.setContentsMargins(4,8,4,4); lo.setSpacing(8)
        ar=QHBoxLayout()
        self.dtb=QPushButton("Draw (D)"); self.dtb.setCheckable(True)
        self.dtb.clicked.connect(lambda c: self.ov.do_draw(c))
        ub=QPushButton("Undo"); ub.setFixedWidth(44); ub.clicked.connect(self.ov.do_undo)
        rrb=QPushButton("Redo"); rrb.setFixedWidth(44); rrb.clicked.connect(self.ov.do_redo)
        clb=QPushButton("Clear"); clb.setFixedWidth(44); clb.setObjectName("r"); clb.clicked.connect(self.ov.do_clear)
        ar.addWidget(self.dtb); ar.addWidget(ub); ar.addWidget(rrb); ar.addWidget(clb); lo.addLayout(ar)
        lo.addWidget(self._hdr("TOOLS"))
        tr=QHBoxLayout()
        tools=[("Pen",ToolType.PEN),("HL",ToolType.HIGHLIGHTER),("Arr",ToolType.ARROW),
               ("Rect",ToolType.RECTANGLE),("Ell",ToolType.ELLIPSE),("Line",ToolType.LINE),
               ("Txt",ToolType.TEXT),("Num",ToolType.NUMBERING),("Ers",ToolType.ERASER)]
        self.tbb={}
        for nm,t in tools:
            b=QPushButton(nm); b.setCheckable(True); b.setFixedHeight(30); b.setChecked(t==self.ov.dt)
            b.clicked.connect(lambda _,tt=t: self._stl(tt)); self.tbb[t]=b; tr.addWidget(b)
        lo.addLayout(tr)
        lo.addWidget(self._hdr("COLORS"))
        cr=QHBoxLayout()
        for c in ["#FF3333","#FF6B35","#FFFF33","#33FF33","#3399FF","#C084FC","#FFFFFF","#000000"]:
            b=QPushButton(); b.setFixedSize(24,24)
            bd="white" if c=="#000000" else "transparent"
            b.setStyleSheet(f"QPushButton{{background:{c};border:2px solid {bd};border-radius:12px;}}"
                            f"QPushButton:hover{{border-color:white;}}")
            b.clicked.connect(lambda _,cc=c: setattr(self.ov,'dc',QColor(cc))); cr.addWidget(b)
        cb=QPushButton(".."); cb.setFixedSize(24,24)
        cb.clicked.connect(lambda: (lambda c: setattr(self.ov,'dc',c) if c.isValid() else None)(QColorDialog.getColor(self.ov.dc,self)))
        cr.addWidget(cb); lo.addLayout(cr)
        wr=QHBoxLayout(); wr.addWidget(QLabel("Width:"))
        self.ws=QSlider(Qt.Orientation.Horizontal); self.ws.setRange(PEN_WIDTH_MIN,PEN_WIDTH_MAX); self.ws.setValue(self.s.draw_width)
        self.wl=QLabel(f"{self.s.draw_width}px")
        self.ws.valueChanged.connect(lambda v: (setattr(self.ov,'dw',v),self.wl.setText(f"{v}px")))
        wr.addWidget(self.ws,1); wr.addWidget(self.wl); lo.addLayout(wr)
        lo.addWidget(self._sep()); lo.addWidget(self._hdr("PAGES"))
        pgr=QHBoxLayout()
        pvb=QPushButton("<"); pvb.setFixedWidth(30); pvb.clicked.connect(self.ov.do_prev_page)
        self.pl=QLabel("1/1"); self.pl.setAlignment(Qt.AlignmentFlag.AlignCenter); self.pl.setStyleSheet("font-weight:bold;")
        nxb=QPushButton(">"); nxb.setFixedWidth(30); nxb.clicked.connect(self.ov.do_next_page)
        ab=QPushButton("+Page"); ab.clicked.connect(self.ov.do_add_page)
        pgr.addWidget(pvb); pgr.addWidget(self.pl,1); pgr.addWidget(nxb); pgr.addWidget(ab)
        lo.addLayout(pgr); lo.addStretch(); return w

    def _mt(self):
        """Marker (straight-line highlighter) tab"""
        w=QWidget(); lo=QVBoxLayout(w); lo.setContentsMargins(4,8,4,4); lo.setSpacing(8)
        # Toggle
        ar=QHBoxLayout()
        self.mkb=QPushButton("Marker (U)"); self.mkb.setCheckable(True)
        self.mkb.clicked.connect(lambda: self.ov.do_marker())
        clb=QPushButton("Clear All"); clb.setFixedWidth(60); clb.setObjectName("r")
        clb.clicked.connect(self.ov.do_clear)
        ar.addWidget(self.mkb); ar.addWidget(clb); lo.addLayout(ar)
        # Info
        lo.addWidget(self._hdr("INFO"))
        info=QLabel("Marker draws straight highlight lines.\n"
                     "Press U to activate, U+U to deactivate.\n"
                     "Click and drag to draw a line.")
        info.setStyleSheet("font-size:11px;color:#94A3B8;"); info.setWordWrap(True); lo.addWidget(info)
        # Color
        lo.addWidget(self._hdr("MARKER COLOR"))
        mcr=QHBoxLayout()
        marker_colors=["#FFFF00","#00FF00","#FF69B4","#00FFFF","#FFA500","#FF3333"]
        for c in marker_colors:
            b=QPushButton(); b.setFixedSize(28,28)
            b.setStyleSheet(f"QPushButton{{background:{c};border:2px solid transparent;border-radius:14px;opacity:0.6;}}"
                            f"QPushButton:hover{{border-color:white;}}")
            b.clicked.connect(lambda _,cc=c: self._set_marker_color(cc))
            mcr.addWidget(b)
        lo.addLayout(mcr)
        # Width
        lo.addWidget(self._hdr("MARKER WIDTH"))
        mwr=QHBoxLayout(); mwr.addWidget(QLabel("Thin"))
        self.mws=QSlider(Qt.Orientation.Horizontal); self.mws.setRange(8,40); self.mws.setValue(HIGHLIGHTER_WIDTH)
        self.mwl=QLabel(f"{HIGHLIGHTER_WIDTH}px")
        self.mws.valueChanged.connect(lambda v: self.mwl.setText(f"{v}px"))
        mwr.addWidget(self.mws,1); mwr.addWidget(self.mwl); mwr.addWidget(QLabel("Thick"))
        lo.addLayout(mwr)
        # Opacity
        lo.addWidget(self._hdr("MARKER OPACITY"))
        mor=QHBoxLayout(); mor.addWidget(QLabel("Light"))
        self.mos=QSlider(Qt.Orientation.Horizontal); self.mos.setRange(10,80); self.mos.setValue(int(HIGHLIGHTER_OPACITY*100))
        self.mol=QLabel(f"{int(HIGHLIGHTER_OPACITY*100)}%")
        self.mos.valueChanged.connect(lambda v: self.mol.setText(f"{v}%"))
        mor.addWidget(self.mos,1); mor.addWidget(self.mol); mor.addWidget(QLabel("Dark"))
        lo.addLayout(mor)
        lo.addStretch(); return w

    def _set_marker_color(self, c):
        """Store marker color for next marker strokes"""
        self.ov._marker_color=c
        self.ov.status.emit(f"Marker color: {c}")

    def _tt(self):
        w=QWidget(); lo=QVBoxLayout(w); lo.setContentsMargins(4,8,4,4); lo.setSpacing(8)
        lo.addWidget(self._hdr("QUICK ACTIONS"))
        for txt,fn,d in [("Freeze (F)",self.ov.do_freeze,False),("Clear all",self.ov.do_clear_all,True),
                          ("Full reset",self.ov.do_reset,True)]:
            b=QPushButton(txt)
            if d: b.setObjectName("r")
            b.clicked.connect(fn); lo.addWidget(b)
        lo.addWidget(self._sep()); lo.addWidget(self._hdr("SETTINGS"))
        dr=QHBoxLayout(); dr.addWidget(QLabel("Freeze dim:"))
        ds=QSlider(Qt.Orientation.Horizontal); ds.setRange(0,120); ds.setValue(self.s.freeze_dim)
        ds.valueChanged.connect(lambda v: setattr(self.s,'freeze_dim',v)); dr.addWidget(ds,1); lo.addLayout(dr)
        sb=QPushButton("Save settings"); sb.clicked.connect(self._save); lo.addWidget(sb)
        lo.addStretch(); return w

    def _connect(self):
        self.ov.zoom_changed.connect(self._oz)
        self.ov.mode_changed.connect(lambda m: self.dtb.setChecked(m=="draw"))
        self.ov.tool_changed.connect(lambda t: [b.setChecked(k.name.lower()==t) for k,b in self.tbb.items()])
        self.ov.page_changed.connect(lambda c,t: self.pl.setText(f"{c+1}/{t}"))
        self.ov.status.connect(self._ss)
        self.zs.valueChanged.connect(lambda v: self.ov.do_zoom_to(v/100))
        # Marker sliders
        self.mws.valueChanged.connect(lambda v: setattr(self.ov,'_marker_width',v))
        self.mos.valueChanged.connect(lambda v: setattr(self.ov,'_marker_opacity',v/100.0))
        # Sync marker button state
        self._mk_sync=QTimer(self); self._mk_sync.timeout.connect(self._sync_marker); self._mk_sync.start(300)

    def _sync_marker(self):
        self.mkb.setChecked(self.ov.marker)

    def _oz(self, z):
        self.zl.setText(f"{z:.1f}x"); self.zs.blockSignals(True); self.zs.setValue(int(z*100)); self.zs.blockSignals(False)
    def _ss(self, msg): self.stl.setText(msg); QTimer.singleShot(3000,lambda: self.stl.setText("Ready"))
    def _shl(self, m): self.ov.hlm=m; [b.setChecked(mm==m) for mm,b in self.hb.items()]
    def _stl(self, t): self.ov.do_tool(t); [b.setChecked(tt==t) for tt,b in self.tbb.items()]

    def _preset(self, key):
        p=PRESETS[key]; self.s.preset=key
        self.s.zoom_step=p["zoom_step"]; self.s.zoom_max=p["zoom_max"]
        self.ov.hlm=HLMode[p["hl_mode"].upper()]; self.ov.hlr=p["hl_r"]
        self.ov.cfx=p["click_fx"]; self.ov.dw=p["draw_width"]
        # Update zoom slider range
        self.zs.blockSignals(True)
        self.zs.setRange(100,int(p["zoom_max"]*100))
        self.zs.blockSignals(False)
        # Update HL size slider
        self.hss.blockSignals(True)
        self.hss.setValue(p["hl_r"])
        self.hss.blockSignals(False)
        # Update draw width slider
        self.ws.blockSignals(True)
        self.ws.setValue(p["draw_width"])
        self.ws.blockSignals(False)
        self.wl.setText(f"{p['draw_width']}px")
        # Update HL checkbox
        self.hlc.blockSignals(True)
        self.hlc.setChecked(True)
        self.hlc.blockSignals(False)
        self.ov.hl=True
        # Update preset buttons (radio behavior)
        for k,b in self.pb.items(): b.setChecked(k==key)
        # Update HL mode buttons
        for m,b in self.hb.items(): b.setChecked(m.name.lower()==p["hl_mode"])
        # Update click fx checkbox
        self.cfc.blockSignals(True)
        self.cfc.setChecked(p["click_fx"])
        self.cfc.blockSignals(False)
        self.ov.status.emit(f"Preset: {p['name']}")
        self.ov.update()

    def _save(self):
        s=self.s; s.hl_on=self.ov.hl; s.hl_mode=self.ov.hlm.name.lower()
        s.hl_r=self.ov.hlr; s.click_fx=self.ov.cfx
        s.draw_color=self.ov.dc.name(); s.draw_width=self.ov.dw
        s.panel_x=self.x(); s.panel_y=self.y(); s.save()
        self.ov.status.emit("Settings saved")
    def _quit(self): self._save(); QApplication.quit()

    def _minimize(self):
        """Minimize panel to tray - move off-screen so shortcuts keep working"""
        self._restore_pos=self.pos()
        self._minimized=True
        self.move(-9999,-9999)
        self.ov.status.emit("Panel minimized (tray)")

    def _restore(self):
        """Restore panel from tray"""
        if hasattr(self,'_minimized') and self._minimized:
            if hasattr(self,'_restore_pos'):
                self.move(self._restore_pos)
            else:
                scr=QApplication.primaryScreen().geometry()
                self.move(scr.width()-370,60)
            self._minimized=False
        self.show()
        self.activateWindow()

    def _toggle_visible(self):
        """Toggle panel visibility for tray click"""
        if hasattr(self,'_minimized') and self._minimized:
            self._restore()
        elif self.isVisible() and self.x()>=0:
            self._minimize()
        else:
            self._restore()

    def _toggle_max(self):
        """Toggle panel between normal and expanded size"""
        if self._maximized:
            self.setFixedWidth(340)
            self._mxb.setText("\u25A1")
            self._maximized=False
        else:
            self.setFixedWidth(500)
            self._mxb.setText("\u25A3")
            self._maximized=True

    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton: self.dragging=True; self.drag_pos=e.globalPosition().toPoint()-self.frameGeometry().topLeft()
    def mouseMoveEvent(self,e):
        if self.dragging: self.move(e.globalPosition().toPoint()-self.drag_pos)
    def mouseReleaseEvent(self,e): self.dragging=False
    def closeEvent(self,e):
        """Close button minimizes to tray instead of quitting"""
        self._save(); self._minimize(); e.ignore()


# ================================================================
#  APP
# ================================================================
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.s=Settings.load(); self.ov=Overlay(self.s); self.pn=Panel(self.ov,self.s)
        scr=QApplication.primaryScreen().geometry()
        if self.s.panel_x>=0: self.pn.move(self.s.panel_x,self.s.panel_y)
        else: self.pn.move(scr.width()-370,60)
        self._tray()
        self.ov.showFullScreen(); self.ov._passthrough(True); self.pn.show()
        # Global keyboard hook for fullscreen app support
        self._ghook = _setup_global_hooks(self)
        print(f"\n  EduZoom v{APP_VERSION} by {APP_AUTHOR}")
        print(f"  Shift+Wheel:Zoom | Z/X:In/Out | Shift x2:Reset")
        print(f"  D:Draw (Dx2:Clear) | U:Marker (Ux2:Off) | H:HL | F:Freeze (Fx2:Screenshot)")
        print(f"  Ix2:Full Capture | Kx2:Window Capture")
        print(f"  G:Lens (Gx2:Off) | L:Lecture | C:Coding | P:Present | Ctrl+X:Quit")
        print(f"  * Global hooks active - shortcuts work over fullscreen apps\n")

    def _tray(self):
        px=QPixmap(32,32); px.fill(QColor(0,0,0,0))
        pt=QPainter(px); pt.setRenderHint(QPainter.RenderHint.Antialiasing)
        g=QLinearGradient(0,0,32,32); g.setColorAt(0,ACCENT); g.setColorAt(1,QColor("#F59E0B"))
        pt.setBrush(QBrush(g)); pt.setPen(Qt.PenStyle.NoPen); pt.drawRoundedRect(2,2,28,28,6,6)
        pt.setPen(QPen(QColor(255,255,255),2)); pt.setFont(QFont("Segoe UI",16,QFont.Weight.Black))
        pt.drawText(QRect(0,0,32,32),Qt.AlignmentFlag.AlignCenter,"E"); pt.end()
        self.tray=QSystemTrayIcon(QIcon(px),self); m=QMenu()
        m.addAction("Show Panel",self.pn._restore); m.addSeparator()
        m.addAction("Zoom Reset",self.ov.do_zoom_reset)
        m.addAction("Draw Toggle",lambda:self.ov.do_draw())
        m.addAction("Marker Toggle",lambda:self.ov.do_marker())
        m.addAction("Highlight",self.ov.do_hl)
        m.addAction("Freeze",self.ov.do_freeze); m.addAction("Lens",self.ov.do_lens)
        m.addSeparator(); m.addAction("Save",self.pn._save)
        m.addSeparator(); m.addAction("Quit",self.pn._quit)
        self.tray.setContextMenu(m); self.tray.setToolTip(f"{APP_NAME} v{APP_VERSION}")
        self.tray.show()
        self.tray.activated.connect(self._tray_click)

    def _tray_click(self, reason):
        if reason==QSystemTrayIcon.ActivationReason.DoubleClick:
            self.pn._restore()
        elif reason==QSystemTrayIcon.ActivationReason.Trigger:
            self.pn._toggle_visible()


# ================================================================
#  GLOBAL KEYBOARD HOOK (works even over fullscreen apps)
# ================================================================
class GlobalKeyHook:
    """Windows low-level keyboard hook. Runs in a background thread.
    Calls Qt callbacks via QTimer.singleShot(0, fn) for thread safety."""

    WH_KEYBOARD_LL = 13
    WM_KEYDOWN = 0x0100
    HC_ACTION = 0

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("vkCode", ctypes.wintypes.DWORD),
                     ("scanCode", ctypes.wintypes.DWORD),
                     ("flags", ctypes.wintypes.DWORD),
                     ("time", ctypes.wintypes.DWORD),
                     ("dwExtraInfo", ctypes.POINTER(ctypes.wintypes.ULONG))]

    HOOKPROC = ctypes.CFUNCTYPE(ctypes.wintypes.LPARAM,
                                 ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM)

    def __init__(self):
        self._cbs = {}   # vk_code -> callable
        self._ctrl_cbs = {}  # vk_code -> callable (with Ctrl held)
        self._hook = None
        self._proc = self.HOOKPROC(self._ll_handler)  # prevent GC

    def on(self, vk, fn):
        self._cbs[vk] = fn

    def on_ctrl(self, vk, fn):
        self._ctrl_cbs[vk] = fn

    def start(self):
        t = threading.Thread(target=self._run, daemon=True)
        t.start()

    def _run(self):
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._hook = user32.SetWindowsHookExW(
            self.WH_KEYBOARD_LL, self._proc,
            kernel32.GetModuleHandleW(None), 0)
        msg = ctypes.wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), 0, 0, 0) != 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _ll_handler(self, nCode, wParam, lParam):
        user32 = ctypes.windll.user32
        if nCode == self.HC_ACTION and wParam == self.WM_KEYDOWN:
            kb = ctypes.cast(lParam, ctypes.POINTER(self.KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            ctrl = user32.GetAsyncKeyState(0x11) & 0x8000  # VK_CONTROL
            if ctrl and vk in self._ctrl_cbs:
                fn = self._ctrl_cbs[vk]
                try: QTimer.singleShot(0, fn)
                except Exception: pass
            elif not ctrl and vk in self._cbs:
                fn = self._cbs[vk]
                try: QTimer.singleShot(0, fn)
                except Exception: pass
        return user32.CallNextHookEx(self._hook, nCode, wParam, lParam)


def _setup_global_hooks(app_obj):
    """Register global keyboard hooks that mirror Panel shortcuts.
    These work even when fullscreen apps have focus."""
    ov = app_obj.ov
    pn = app_obj.pn
    h = GlobalKeyHook()

    # VK codes
    VK = {
        'D': 0x44, 'Z': 0x5A, 'X': 0x58, 'H': 0x48,
        'F': 0x46, 'U': 0x55, 'G': 0x47, 'L': 0x4C,
        'C': 0x43, 'P': 0x50, 'E': 0x45, 'R': 0x52,
        'B': 0x42, 'W': 0x57, 'Y': 0x59, 'O': 0x4F,
        'I': 0x49, 'K': 0x4B,
        'ESC': 0x1B, 'TAB': 0x09, 'DEL': 0x2E,
        'PGUP': 0x21, 'PGDN': 0x22,
        'PLUS': 0xBB, 'MINUS': 0xBD,
        '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34,
        '5': 0x35, '6': 0x36, '7': 0x37, '8': 0x38,
    }

    # Core toggles
    h.on(VK['D'], ov.do_d_press)
    h.on(VK['Z'], lambda: ov.do_zoom_in(QCursor.pos()))
    h.on(VK['X'], lambda: ov.do_zoom_out(QCursor.pos()))
    h.on(VK['H'], ov.do_hl)
    h.on(VK['F'], ov.do_f_press)
    h.on(VK['U'], ov.do_u_press)
    h.on(VK['G'], ov.do_g_press)
    h.on(VK['I'], ov.do_i_press)
    h.on(VK['K'], ov.do_k_press)
    h.on(VK['ESC'], ov.do_esc)

    # Presets
    h.on(VK['L'], lambda: pn._preset("lecture"))
    h.on(VK['C'], lambda: pn._preset("coding"))
    h.on(VK['P'], lambda: pn._preset("presentation"))

    # Tools 1-8, E
    h.on(VK['1'], lambda: ov.do_tool(ToolType.PEN))
    h.on(VK['2'], lambda: ov.do_tool(ToolType.HIGHLIGHTER))
    h.on(VK['3'], lambda: ov.do_tool(ToolType.ARROW))
    h.on(VK['4'], lambda: ov.do_tool(ToolType.RECTANGLE))
    h.on(VK['5'], lambda: ov.do_tool(ToolType.ELLIPSE))
    h.on(VK['6'], lambda: ov.do_tool(ToolType.LINE))
    h.on(VK['7'], lambda: ov.do_tool(ToolType.TEXT))
    h.on(VK['8'], lambda: ov.do_tool(ToolType.NUMBERING))
    h.on(VK['E'], lambda: ov.do_tool(ToolType.ERASER))

    # Colors
    h.on(VK['R'], lambda: setattr(ov, 'dc', QColor("#FF3333")))
    h.on(VK['B'], lambda: setattr(ov, 'dc', QColor("#3399FF")))
    h.on(VK['W'], lambda: setattr(ov, 'dc', QColor("#FFFFFF")))
    h.on(VK['Y'], lambda: setattr(ov, 'dc', QColor("#FFFF33")))
    h.on(VK['O'], lambda: setattr(ov, 'dc', QColor("#FF6B35")))

    # Width
    h.on(VK['PLUS'], lambda: setattr(ov, 'dw', min(ov.dw+1, PEN_WIDTH_MAX)))
    h.on(VK['MINUS'], lambda: setattr(ov, 'dw', max(ov.dw-1, PEN_WIDTH_MIN)))

    # Pages
    h.on(VK['PGDN'], ov.do_next_page)
    h.on(VK['PGUP'], ov.do_prev_page)
    h.on(VK['TAB'], ov.do_hl_cycle)
    h.on(VK['DEL'], ov.do_clear)

    # Ctrl combos
    h.on_ctrl(VK['Z'], ov.do_undo)
    h.on_ctrl(VK['Y'], ov.do_redo)
    h.on_ctrl(VK['X'], pn._quit)

    h.start()
    return h

def main():
    if hasattr(Qt,'HighDpiScaleFactorRoundingPolicy'):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app=QApplication(sys.argv); app.setApplicationName(APP_NAME); app.setApplicationVersion(APP_VERSION)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet("QToolTip{background:#0F172A;color:#F1F5F9;border:1px solid #FF6B35;padding:6px 10px;border-radius:6px;font-family:'Segoe UI';}")
    w=App(); sys.exit(app.exec())

if __name__=="__main__": main()
