#!/usr/bin/env python3
"""Bounded source model of selected Kintsura clip/hit/scroll effects, not native."""
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json

PIN="82c548e3c433f53bc1cd372cdec4654faa1dd41c"
PINS={
 "kit/kit.syl":"b47001cd24dccb9a05b7ad9777847a22dc2993b8e1acbb517cb9789322c3697d",
 "kit/scroll.syl":"fb8a73d52c2faf46742cc3dee8605cc40b02ff44c129499abc52541bc27f11f2",
 "kit/tokens.syl":"5739bfccea6c20daecd04671455386a5dffe3f4aad9b00118794bb9a824302b4",
 "gfx/raster.syl":"995f2df5491a3aeead094754ff9dfc110fee0894ae22089aad8f1a3649c97a9f",
}
MIN_TOUCH=44
OVERSCAN=120


def sha(data):return hashlib.sha256(data).hexdigest()


def require(ok,why):
    if not ok:raise ValueError(why)


def i32(x):
    require(type(x) is int and -(1<<31)<=x<(1<<31),"outside modeled signed-i32 arithmetic domain")
    return x


def plus(x,y):return i32(i32(x)+i32(y))
def minus(x,y):return i32(i32(x)-i32(y))
def twice(x,y):return i32(i32(x)*i32(y))


def clip(box,outer):
    x0,y0,x1,y1=box;cx0,cy0,cx1,cy1=outer
    nx=max(x0,cx0);ny=max(y0,cy0)
    return nx,ny,max(nx,min(x1,cx1)),max(ny,min(y1,cy1))


def endpoints(x,y,w,h):return i32(x),i32(y),plus(x,w),plus(y,h)


def project(logical,origin,scale,width,height):
    x0,y0,x1,y1=logical
    raw=(twice(plus(x0,origin),scale),twice(y0,scale),twice(plus(x1,origin),scale),twice(y1,scale))
    return raw,clip(raw,(0,0,width,height))


def bind_sources(root):
    texts={}
    for path,h in PINS.items():
        raw=(root/path).read_bytes()
        require(sha(raw)==h,"Kintsura provider changed: "+path)
        texts[path]=raw.decode()
    # Contiguous line excerpts plus exact provider hashes, not a claim of an
    # interpreter for arbitrary toolkit source.
    kit,scroll,tokens,raster=(texts[k] for k in PINS)
    def ordered(source,markers):
        at=-1
        for key in markers:
            at=source.find(key,at+1)
            require(at>=0,"missing ordered source anchor: "+key)
    k_hit=kit[kit.index("fn k_hit("):kit.index("fn hit_set_url(")]
    ordered(k_hit,("ui.rec == 0 || ui.ox != 0","x + w","w >= TOUCH_MIN && h >= TOUCH_MIN",
                   "x1 - x0 < TOUCH_MIN || y1 - y0 < TOUCH_MIN","ui.hdrop = ui.hdrop + 1",
                   "ui.nhit >= ui.hcap","hp.lp","hp.up = 0","ui.nhit = ui.nhit + 1"))
    ordered(kit,("fn ui_clip_apply(","(ui.cx0 + ui.ox) * ui.sc","fn ui_clip_set(",
                 "let o: i32 = ui.ox","ui.ox = c.ox","ui_clip_apply(ui);","ui.ox = o;",
                 "fn ui_clip(","if (ui.cx1 < ui.cx0)","if (ui.cy1 < ui.cy0)","ui_clip_apply(ui);"))
    ordered(scroll,("fn sv_beginx(","if (ui.nsv < 16)","ui_clip(ui, x - bx, y, w + bx * 2, h)",
                    "ui.v_on = 1","return y - off_i;", "fn sv_end(","sc.max_off = content_h - sc.vh",
                    "sc.pull = -sc.off","sc.off = sc.max_off as f64","ui_clip_set(ui, saved)",
                    "ui.v_on = 0","sv_pull_draw(ui, sc)"))
    ordered(raster,("fn surf_clip(","let ax0: i32 = cl_max(x0, 0)","if (ax1 < ax0)",
                    "s.clx0 = ax0; s.cly0 = ay0; s.clx1 = ax1; s.cly1 = ay1;",
                    "fn fill_rect(","let x0: i32 = cl_max(x, s.clx0)","if (x1 <= x0 || y1 <= y0)","if (alpha >= 255)"))
    require("const TOUCH_MIN: i32 = 44;" in tokens,"changed touch minimum")
    require("const SV_OVERSCAN: i32 = 120;" in scroll,"changed overscan constant")


@dataclass(frozen=True)
class Saved:
    logical:tuple[int,int,int,int]
    origin:int


@dataclass
class Scroll:
    key:int
    off8:int
    pinned:int=0
    mode:int=0
    vx:int=0
    vy:int=0
    vw:int=0
    vh:int=0
    content:int=0
    max_off:int=0
    pull8:int=0


class Model:
    # Internal immutable fact cache deliberately excluded from observation.
    def __init__(self,logical=(0,0,100,100),origin=0,scale=1,surface=(240,150),cap=16,rec=1,audit=1,logical_width=100,
                 variant="stock"):
        require(scale in (1,2,3) and 1<=min(surface) and max(surface)<=512,"outside fixture raster domain")
        self.logical=logical
        self.origin=origin
        self.scale=scale
        self.width,self.height=surface
        self.logical_width=logical_width
        self.device=(0,0,*surface)
        self.cap=cap;self.rec=rec;self.audit=audit
        self.hdrop=0;self.ov=0
        self.hits=[];self.scroll_registry=[];self.logs=[]
        self.pixels=bytearray(self.width*self.height)
        self.v=(0,-100000,100000,0,0,0)
        self.variant=variant
        self._cache=OrderedDict()
        self.cost={"pure_projections":0,"cache_hits":0,"apply_calls":0,"surface_store_words":0}

    def save(self):
        return Saved(self.logical,self.origin)

    def do_apply(self):
        self.cost["apply_calls"]+=1
        key=(self.logical,self.origin,self.scale,self.width,self.height)
        if self.variant=="cache_missing_origin":
            key=(self.logical,self.scale,self.width,self.height)
        elif self.variant=="cache_missing_surface":
            key=(self.logical,self.origin,self.scale)
        cache=self.variant in ("memo","cache_missing_origin","cache_missing_surface","memo_skips_stores")
        reused=cache and key in self._cache
        if reused:
            self.cost["cache_hits"]+=1
            raw,result=self._cache[key]
            self._cache.move_to_end(key)
        else:
            self.cost["pure_projections"]+=1
            raw,result=project(self.logical,self.origin,self.scale,self.width,self.height)
            if cache:
                self._cache[key]=(raw,result)
                if len(self._cache)>2:self._cache.popitem(last=False)
        if self.variant=="memo_skips_stores" and reused:return
        self.device=result
        self.cost["surface_store_words"]+=4
        self.logs.append(("apply",self.origin,self.logical,raw,self.device))

    def narrow(self,x,y,w,h):
        next_clip=clip(endpoints(x,y,w,h),self.logical)
        if self.variant=="miss_no_write" and (next_clip[0]==next_clip[2] or next_clip[1]==next_clip[3]):return
        self.logical=next_clip
        self.do_apply()

    def restore(self,token):
        self.logical=token.logical
        active=self.origin
        if self.variant!="restore_applies_current_origin":self.origin=token.origin
        self.do_apply()
        if self.variant!="restore_leaks_origin":self.origin=active
        self.logs.append(("restore-return",self.origin,self.device))

    def raw_surface_override(self,value):
        self.device=clip(value,(0,0,self.width,self.height))
        self.logs.append(("raw-surface",self.device))
        self.cost["surface_store_words"]+=4

    def hit(self,x,y,w,h,ident,role,state,act,arg,label_id,label):
        # label_id is a symbolic retained owner id; the fixture cannot
        # reproduce a particular process pointer value.
        if self.rec==0 or (self.origin!=0 and self.variant!="hit_leaks_origin"):return
        if self.variant=="capacity_first" and len(self.hits)>=self.cap:return
        x0,y0,x1,y1=endpoints(x,y,w,h)
        size=w>=MIN_TOUCH and h>=MIN_TOUCH
        if size or self.variant=="always_clip_undersized":
            r=self.logical
            x0,y0,x1,y1=max(x0,r[0]),max(y0,r[1]),min(x1,r[2]),min(y1,r[3])
            dw,dh=minus(x1,x0),minus(y1,y0)
            rejects=(dw<=MIN_TOUCH or dh<=MIN_TOUCH) if self.variant=="reject_equal_44" else (dw<MIN_TOUCH or dh<MIN_TOUCH)
            if rejects:
                self.hdrop+=1;self.logs.append(("hit-drop",ident,self.hdrop));return
        if len(self.hits)>=self.cap:return
        hit=(x0,y0,minus(x1,x0),minus(y1,y0),ident,role,state,act,arg,label_id,label.hex(),len(label),0,0)
        self.hits.append(hit);self.logs.append(("hit-append",hit))

    def audit_x(self,x0,x1,label):
        if self.audit==0 or self.origin!=0:return
        if x0<-0.01 or x1>self.logical_width+0.01:
            self.ov+=1;self.logs.append(("overflow: "+label,self.ov))

    def draw(self,x,y,w,h,byte,label):
        # Deterministic opaque already-color-resolved layer, not a theme,
        # alpha compositor or production scroll chrome. Same clip bounds.
        dx0,dy0,dx1,dy1=endpoints(x,y,w,h)
        cx0,cy0,cx1,cy1=self.device
        l,t,r,b=max(dx0,cx0),max(dy0,cy0),min(dx1,cx1),min(dy1,cy1)
        self.logs.append(("draw",label,self.v[0],self.origin,self.device,(l,t,r,b)))
        if w<=0 or h<=0 or r<=l or b<=t:return
        require(0<=l<r<=self.width and 0<=t<b<=self.height,"paint requires clipped surface")
        for row in range(t,b):
            at=row*self.width+l
            self.pixels[at:at+r-l]=bytes([byte])*(r-l)

    def begin(self,s,x,y,w,h,bleed):
        s.vx,s.vy,s.vw,s.vh=x,y,w,h
        if len(self.scroll_registry)<16:
            if self.variant=="bleed_widens_viewport":
                viewport=(minus(x,bleed),y,plus(w,twice(bleed,2)),h,s.key)
            else:viewport=(x,y,w,h,s.key)
            self.scroll_registry.append(viewport)
            self.logs.append(("register",viewport))
        self.narrow(minus(x,bleed),y,plus(w,twice(bleed,2)),h)
        self.v=(1,minus(y,OVERSCAN),plus(plus(y,h),OVERSCAN),0,0,0)
        # Offsets are restricted to finite eighths, so the source's exact
        # +/- .5 and truncation can be modeled with the signed integer below.
        off=(s.off8+4)//8 if s.off8>=0 else -((-s.off8+4)//8)
        result=minus(y,off)
        self.logs.append(("viewport-open",self.v,result))
        return result

    def visibility(self,y,h):
        active,lower,upper,items,drawn,skipped=self.v
        if not active:return 1
        visible=not (plus(y,h)<=lower or y>=upper)
        self.v=(active,lower,upper,items+1,drawn+int(visible),skipped+int(not visible))
        return int(visible)

    def end(self,s,saved,content_h,chrome):
        s.content=content_h;s.max_off=max(0,minus(content_h,s.vh))
        s.pull8=-s.off8 if s.off8<0 else 0
        if s.pinned and s.mode in (0,1):s.off8=twice(s.max_off,8)
        self.logs.append(("scroll-state",s.content,s.max_off,s.pull8,s.off8))
        if self.variant=="chrome_before_restore":self.draw(*chrome)
        self.restore(saved)
        self.v=(0,-100000,100000,*self.v[3:])
        self.logs.append(("viewport-closed",self.v))
        if self.variant!="chrome_before_restore":self.draw(*chrome)

    def snapshot(self):
        return {"logical":self.logical,"device":self.device,"origin":self.origin,"scale":self.scale,
                "surface_size":(self.width,self.height),"hits":self.hits,"hdrop":self.hdrop,
                "overflow":self.ov,"viewport":self.v,"scroll_registry":self.scroll_registry,
                "trace":self.logs,"painted":sum(v!=0 for v in self.pixels),
                "pixel_bytes_sha256":sha(bytes(self.pixels))}
