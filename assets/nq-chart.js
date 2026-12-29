/* ============================================================================
   NQChart v1.0 — موتورِ چارتِ کانواسیِ نورث‌من‌کانت
   ----------------------------------------------------------------------------
   چارتِ سبکِ تریدینگ‌ویو، ساخته‌شده از صفر — بدونِ حتی یک خط کدِ بیرونی:
   ▸ فضای مختصاتِ منطقی (اندیسِ کندل) — پن با درگ، زوم با چرخِ موس و پینچ، اینرسی
   ▸ مقیاسِ قیمتِ خودکار در سه مودِ TV: نرمال · لگاریتمی · درصدی (+ حاشیه‌های مقیاس)
   ▸ محورِ زمان با تیک‌های لنگرشده به مرزِ ساعت/روز/ماه/سال — سبکِ تریدینگ‌ویو
   ▸ کراس‌هیر با اسنپ به کندل + برچسبِ قیمت/زمان + همگام‌سازیِ بین‌پنلی
   ▸ سری‌ها: کندل (با رنگِ هر کندل) · میله‌ای · خط (ساده/پله‌ای/نقطه‌دار) · ناحیه
     · بیس‌لاین · هیستوگرام + priceLine + چیپِ آخرین مقدار روی محور + مارکرها
   ▸ API عیناً همان‌است که اپ استفاده می‌کند — جایگزینِ مستقیمِ کتابخانه‌ی قبلی
   ========================================================================== */
(function(global){
'use strict';

/* ---------- ثابت‌های سازگار با API قبلی ---------------------------------- */
var CrosshairMode={Normal:0,Magnet:1};
var LineStyle={Solid:0,Dotted:1,Dashed:2,LargeDashed:3,SparseDotted:4};
var LineType={Simple:0,WithSteps:1};
var PriceScaleMode={Normal:0,Logarithmic:1,Percentage:2};
var DASH=[[],[1,3],[4,3],[8,5],[2,4]];
var MONTHS=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
var TIME_AX_H=25, MIN_AX_W=44, MAX_AX_W=150, MIN_B=0.5, MAX_B=120;

/* ---------- ابزارهای کوچک ------------------------------------------------ */
function clamp(v,a,b){ return v<a?a:(v>b?b:v); }
function isObj(v){ return v&&typeof v==='object'&&!Array.isArray(v); }
function merge(d,s){ for(var k in s){ var v=s[k];
  if(isObj(v)&&isObj(d[k])) merge(d[k],v); else d[k]=v; } return d; }
function niceStep(raw){ if(!(raw>0)) return 1;
  var e=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10)); var f=raw/e;
  return (f<1.5?1:(f<3?2:(f<7?5:10)))*e; }
function fmtVol(v){ var a=Math.abs(v);
  if(a>=1e9) return (v/1e9).toFixed(2)+'B';
  if(a>=1e6) return (v/1e6).toFixed(2)+'M';
  if(a>=1e3) return (v/1e3).toFixed(2)+'K';
  return v.toFixed(2); }
function lum(c){ if(typeof c!=='string'||c[0]!=='#') return 255;
  var h=c.slice(1); if(h.length===3) h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
  var n=parseInt(h,16); if(isNaN(n)) return 255;
  return ((n>>16&255)*299+(n>>8&255)*587+(n&255)*114)/1000; }
function alpha0(c){ if(typeof c!=='string') return false;
  var m=/rgba?\([^)]*,\s*([0-9.]+)\s*\)/.exec(c);
  return m? parseFloat(m[1])===0 : false; }
function rr(ctx,x,y,w,h,r){ r=Math.min(r,w/2,h/2);
  ctx.beginPath();
  ctx.moveTo(x+r,y); ctx.lineTo(x+w-r,y); ctx.arc(x+w-r,y+r,r,-Math.PI/2,0);
  ctx.lineTo(x+w,y+h-r); ctx.arc(x+w-r,y+h-r,r,0,Math.PI/2);
  ctx.lineTo(x+r,y+h); ctx.arc(x+r,y+h-r,r,Math.PI/2,Math.PI);
  ctx.lineTo(x,y+r); ctx.arc(x+r,y+r,r,Math.PI,Math.PI*1.5); ctx.closePath(); }

/* ---------- گزینه‌های پیش‌فرض (سبکِ تریدینگ‌ویو) --------------------------- */
function defOpts(){ return {
  autoSize:true, width:0, height:0,
  layout:{ background:{type:'solid',color:'#131722'}, textColor:'#b2b5be',
           fontFamily:'-apple-system, sans-serif', fontSize:11 },
  grid:{ vertLines:{visible:true,color:'#2a2e39'}, horzLines:{visible:true,color:'#2a2e39'} },
  rightPriceScale:{ visible:true, borderColor:'#2a2e39', entireTextOnly:false,
                    scaleMargins:{top:0.2,bottom:0.1}, mode:PriceScaleMode.Normal },
  leftPriceScale:{ visible:false, scaleMargins:{top:0.2,bottom:0.1}, mode:PriceScaleMode.Normal },
  timeScale:{ visible:true, borderColor:'#2a2e39', timeVisible:false, secondsVisible:true,
              rightOffset:4, barSpacing:6, fixLeftEdge:false },
  crosshair:{ mode:CrosshairMode.Normal,
    vertLine:{color:'#9598a1',width:1,style:LineStyle.LargeDashed,visible:true,
              labelVisible:true,labelBackgroundColor:'#4c525e'},
    horzLine:{color:'#9598a1',width:1,style:LineStyle.LargeDashed,visible:true,
              labelVisible:true,labelBackgroundColor:'#4c525e'} },
  watermark:{ visible:false, text:'', fontSize:40, color:'rgba(148,163,184,0.06)',
              fontFamily:'-apple-system, sans-serif', fontStyle:'' },
  localization:{ priceFormatter:null },
  handleScroll:true, handleScale:true
};}

/* ---------- چارت --------------------------------------------------------- */
function NQChart(el, userOpts){
  var o=defOpts(); if(userOpts) merge(o,userOpts);
  this.o=o; this._el=el;
  var cv=document.createElement('canvas');
  cv.style.cssText='position:absolute;left:0;top:0;width:100%;height:100%;display:block;';
  cv.style.touchAction='none';
  el.appendChild(cv);
  this.cv=cv; this.ctx=cv.getContext('2d');
  this._ser=[];                       /* سری‌ها به ترتیبِ افزودن */
  this._sc={};                        /* مقیاس‌ها: id → {margins, mode} */
  this._sc.right={ margins:Object.assign({},o.rightPriceScale.scaleMargins),
                   mode:o.rightPriceScale.mode||0 };
  this._mDef={ top:o.rightPriceScale.scaleMargins.top, bottom:o.rightPriceScale.scaleMargins.bottom };
  this._sc.vol  ={ margins:{top:0.8,bottom:0}, mode:0 };
  this._b=clamp(o.timeScale.barSpacing,MIN_B,MAX_B);
  this._from=0;
  this._w=el.clientWidth||300; this._h=el.clientHeight||150;
  this._axW=64;
  this._pinRight=true;
  this._cross=null;
  this._cbC=[]; this._cbK=[]; this._cbR=[];
  this._dirty=true; this._needRange=false;
  this._dead=false;
  this._mode=null; this._pts=new Map(); this._vx=0; this._ltx=0; this._lx=0;
  this._infoR=null;

  var self=this;
  function applySize(){
    if(self._dead) return;
    var w=el.clientWidth, h=el.clientHeight;
    if(!w||!h) return;                 /* عنصر مخفی — اندازه‌ی آخر را نگه دار */
    self._w=w; self._h=h;
    var r=window.devicePixelRatio||1;
    cv.width=Math.round(w*r); cv.height=Math.round(h*r);
    self.ctx.setTransform(r,0,0,r,0,0);
    if(self._pinRight && self._n()>0) self._toRight();
    self._dirty=true;
  }
  this._applySize=applySize;
  if(window.ResizeObserver){ this._ro=new window.ResizeObserver(applySize); this._ro.observe(el); }
  applySize();

  cv.addEventListener('pointerdown', function(e){ self._pdown(e); });
  cv.addEventListener('pointermove', function(e){ self._pmove(e); });
  cv.addEventListener('pointerup',   function(e){ self._pup(e); });
  cv.addEventListener('pointercancel',function(e){ self._pup(e); });
  cv.addEventListener('pointerleave',function(e){ self._pleave(e); });
  cv.addEventListener('wheel',       function(e){ self._wheel(e); }, {passive:false});
  cv.addEventListener('dblclick',    function(e){ self._dbl(e); });
  cv.addEventListener('click',       function(e){ self._click(e); });
  this._toRight();
  this._loop();
}

/* ---------- هندسه‌ی نمودار ----------------------------------------------- */
NQChart.prototype._plot=function(){
  var axW = this.o.rightPriceScale.visible===false ? 0 : this._axW;
  var tH  = this.o.timeScale.visible===false ? 0 : TIME_AX_H;
  return { w:Math.max(10,this._w-axW), h:Math.max(10,this._h-tH),
           axW:axW, tH:tH, W:this._w, H:this._h };
};
/* سریِ «اصلی» برای محورِ زمان: اولین سریِ غیرِهیستوگرام با داده */
NQChart.prototype._prim=function(){
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(S.kind!=='hist' && S.data.length) return S; }
  return this._ser[0]||null;
};
NQChart.prototype._n=function(){ var S=this._prim(); return S? S.data.length : 0; };
NQChart.prototype._rangeNow=function(){ var P=this._plot();
  return { from:this._from, to:this._from+P.w/this._b }; };
NQChart.prototype._toRight=function(){ var P=this._plot(), n=this._n();
  var ro=this.o.timeScale.rightOffset||0;
  if(n>0){ this._from=(n-1+ro)-P.w/this._b; this._pinRight=true; } };
NQChart.prototype._clamp=function(){
  var P=this._plot(), n=this._n(), tso=this.o.timeScale;
  var ro=tso.rightOffset||0, vis=P.w/this._b;
  var to=this._from+vis;
  var maxTo=n-1+Math.max(ro, vis*0.5);
  if(to>maxTo) to=maxTo;
  if(to<1) to=1;
  this._from=to-vis;
  var minFrom=tso.fixLeftEdge? 0 : -vis*0.5;
  if(this._from<minFrom) this._from=minFrom;
  this._pinRight = n>0 && (to>=n-1+ro-0.51);
};
/* اندیسِ کندل از زمان (جستجوی دودویی) — برای مارکرها و تبدیل‌ها */
NQChart.prototype._idxOfTime=function(t){
  var S=this._prim(); if(!S) return -1;
  var d=S.data, lo=0, hi=d.length-1;
  while(lo<=hi){ var m=(lo+hi)>>1;
    if(d[m].time===t) return m;
    if(d[m].time<t) lo=m+1; else hi=m-1; }
  return -1;
};

/* ---------- سطحِ مقیاس: خودکار+مود+نگاشتِ y ------------------------------ */
NQChart.prototype._onScale=function(S,id){ return (S.o.priceScaleId||'right')===id; };
NQChart.prototype._pctBase=function(id,i0){
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(S.o.visible===false||!this._onScale(S,id)||!S.data.length) continue;
    var d=S.data[clamp(i0,0,S.data.length-1)];
    if(d){ var b=d.close!=null? d.close : d.value; if(b>0) return b; } }
  return 1;
};
NQChart.prototype._scaleInfo=function(id,P,rng){
  var sc=this._sc[id]||{margins:{top:0.2,bottom:0.1},mode:0};
  var n=this._n();
  var i0=clamp(Math.floor(rng.from),0,n-1), i1=clamp(Math.ceil(rng.to),0,n-1);
  var mn=Infinity, mx=-Infinity;
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(!this._onScale(S,id)||S.o.visible===false||!S.data.length) continue;
    var prov=S.o.autoscaleInfoProvider;
    if(prov){ var r=prov(S);
      if(r&&r.priceRange){ if(r.priceRange.minValue<mn) mn=r.priceRange.minValue;
        if(r.priceRange.maxValue>mx) mx=r.priceRange.maxValue; }
      continue; }
    for(var k=i0;k<=i1;k++){ var d=S.data[k]; if(!d) continue;
      if(d.low!=null){ if(d.low<mn) mn=d.low; if(d.high>mx) mx=d.high; }
      else if(d.value!=null){ if(d.value<mn) mn=d.value; if(d.value>mx) mx=d.value; } } }
  if(!isFinite(mn)){ mn=0; mx=1; }
  if(!(mx>mn)) mx=mn+Math.max(Math.abs(mn)*1e-6,1e-6);
  var mode=sc.mode||0, base=null, tmin, tmax;
  if(mode===PriceScaleMode.Logarithmic && mn<=0) mode=PriceScaleMode.Normal;
  if(mode===PriceScaleMode.Percentage){ base=this._pctBase(id,i0);
    tmin=(mn-base)/base*100; tmax=(mx-base)/base*100; }
  else if(mode===PriceScaleMode.Logarithmic){
    tmin=Math.log(Math.max(mn,1e-12)); tmax=Math.log(Math.max(mx,1e-12)); }
  else { tmin=mn; tmax=mx; }
  if(!(tmax>tmin)) tmax=tmin+1e-9;
  var top=sc.margins.top!=null? sc.margins.top : 0.2;
  var bot=sc.margins.bottom!=null? sc.margins.bottom : 0.1;
  var y1=P.h*(1-bot), y0=P.h*top;
  var self=this;
  function yOfT(t){ return y1-(t-tmin)/(tmax-tmin)*(y1-y0); }
  function toT(v){ return mode===PriceScaleMode.Logarithmic? Math.log(Math.max(v,1e-12))
    : mode===PriceScaleMode.Percentage? (v-base)/base*100 : v; }
  function fromT(t){ return mode===PriceScaleMode.Logarithmic? Math.pow(10,t)
    : mode===PriceScaleMode.Percentage? (t/100+1)*base : t; }
  return { sc:sc, mode:mode, base:base, mn:mn, mx:mx, P:P,
           tmin:tmin, tmax:tmax, yOfT:yOfT, toT:toT, fromT:fromT,
           yOf:function(v){ return yOfT(toT(v)); },
           priceAt:function(y){ return fromT(tmin+(y1-y)/(y1-y0)*(tmax-tmin)); },
           fmt:self._scaleFmt(id) };
};
/* فرمتِ برچسب‌های مقیاس: priceFormatterِ اپ یا priceFormatِ خودِ سری */
NQChart.prototype._scaleFmt=function(id){
  var locf=this.o.localization&&this.o.localization.priceFormatter;
  if(id==='right'&&locf) return locf;
  var S=null;
  for(var i=0;i<this._ser.length;i++){ var s=this._ser[i];
    if(this._onScale(s,id)&&s.o.visible!==false&&s.data.length){ S=s; break; } }
  var pf=(S&&S.o.priceFormat)||{};
  if(pf.type==='volume') return fmtVol;
  var pr=(pf.precision!=null)? pf.precision
       : (pf.minMove? Math.round(-Math.log(pf.minMove)/Math.LN10) : 2);
  return function(v){ return v.toFixed(pr); };
};
/* تیک‌های قیمت — الگوی ۱/۲/۲.۵/۵ در سه مود */
NQChart.prototype._priceTicks=function(info){
  var P=info.P, out=[];
  var target=Math.max(2,Math.floor(P.h/38));
  if(info.mode===PriceScaleMode.Percentage){
    var st=niceStep((info.tmax-info.tmin)/target);
    for(var t=Math.ceil(info.tmin/st)*st; t<=info.tmax; t+=st){
      var y=info.yOfT(t);
      out.push({y:y, txt:(t>=0?'':'-')+Math.abs(t).toFixed(2)+'%'}); }
    return out; }
  var st2=niceStep((info.mx-info.mn)/target);
  for(var p=Math.ceil(info.mn/st2)*st2; p<=info.mx; p+=st2)
    out.push({y:info.yOf(p), txt:info.fmt(p)});
  return out;
};
/* سطحِ مرزِ زمانیِ هر کندل: ۴=سال ۳=ماه ۲=روز ۱=ساعت ۰=هیچ (UTC مثل TV) */
NQChart.prototype._lvl=function(t){
  var d=new Date(t*1000);
  if(d.getUTCDate()===1&&d.getUTCMonth()===0) return 4;
  if(d.getUTCDate()===1) return 3;
  if(d.getUTCHours()===0&&d.getUTCMinutes()===0) return 2;
  if(d.getUTCMinutes()===0) return 1;
  return 0;
};
NQChart.prototype._lblT=function(t,lvl){
  var d=new Date(t*1000), o=this.o.timeScale;
  var M=MONTHS[d.getUTCMonth()];
  if(lvl>=4) return String(d.getUTCFullYear());
  if(lvl>=3) return M;
  if(lvl===2) return d.getUTCDate()+' '+M;
  if(o.timeVisible){
    var s=('0'+d.getUTCHours()).slice(-2)+':'+('0'+d.getUTCMinutes()).slice(-2);
    if(o.secondsVisible){ var sec=d.getUTCSeconds();
      if(sec||this._primSec()<60) s+=':'+('0'+sec).slice(-2); }
    return s; }
  return d.getUTCDate()+' '+M;
};
NQChart.prototype._primSec=function(){ var S=this._prim();
  if(!S||S.data.length<2) return 900;
  return S.data[1].time-S.data[0].time; };
/* تیک‌های زمان: از راست به چپ، لنگر روی بالاترین مرزِ نزدیک — فاصله‌ی ≥۷۰px */
NQChart.prototype._timeTicks=function(P,rng){
  var n=this._n(); if(n<1) return [];
  var i0=clamp(Math.floor(rng.from),0,n-1), i1=clamp(Math.ceil(rng.to),0,n-1);
  if(i1<i0) return [];
  var span=i1-i0+1;
  var maxN=Math.max(2,Math.floor(P.w/85));
  var step=Math.max(1,Math.round(span/maxN));
  var half=Math.max(1,Math.round(step/2));
  var out=[], lastX=-1e9;
  var k=i1;
  while(k>=i0){
    var best=k, bl=-1;
    for(var j=Math.max(i0,k-half); j<=Math.min(i1,k+half); j++){
      var L=this._lvl(this._prim().data[j].time);
      if(L>bl){ bl=L; best=j; } }
    var x=(best-rng.from)*this._b;
    if(out.length && lastX-x<70){ k-=step; continue; }
    out.push({x:x, t:this._prim().data[best].time, lvl:bl});
    lastX=x; k-=step;
  }
  return out;
};

/* ==========================================================================
   رندر
   ========================================================================== */
NQChart.prototype.draw=function(){
  var ctx=this.ctx, o=this.o, P=this._plot();
  ctx.fillStyle=(o.layout&&o.layout.background&&o.layout.background.color)||'#131722';
  ctx.fillRect(0,0,this._w,this._h);
  var n=this._n();
  if(n<1||!this._prim()){ this._watermark(ctx,P); return; }
  var rng=this._rangeNow();
  var infoR=this._scaleInfo('right',P,rng);
  this._infoR=infoR;
  this._watermark(ctx,P);
  this._gridAxes(ctx,P,rng,infoR);
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(S.o.visible===false||!S.data.length) continue;
    var sid=S.o.priceScaleId||'right';
    var info=(sid==='right')? infoR : this._scaleInfo(sid,P,rng);
    this._drawSeries(ctx,S,P,rng,info);
  }
  ctx.save(); ctx.beginPath(); ctx.rect(0,0,P.w,P.h); ctx.clip();
  this._drawMarkers(ctx,P,rng,infoR);
  ctx.restore();
  this._drawPriceLines(ctx,P,infoR);
  this._drawCross(ctx,P,rng,infoR);
};
NQChart.prototype._watermark=function(ctx,P){
  var w=this.o.watermark;
  if(!w||!w.visible||!w.text) return;
  ctx.font=(w.fontStyle? w.fontStyle+' ':'')+w.fontSize+'px '+w.fontFamily;
  ctx.fillStyle=w.color; ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.fillText(w.text, P.w/2, P.h/2);
};
NQChart.prototype._gridAxes=function(ctx,P,rng,infoR){
  var o=this.o, H=this._h;
  var fnt='400 '+o.layout.fontSize+'px '+o.layout.fontFamily;
  /* خطوط و برچسب‌های افقی از تیک‌های قیمت */
  var ticks=this._priceTicks(infoR), maxW=0;
  ctx.font=fnt;
  for(var i=0;i<ticks.length;i++){ var t=ticks[i];
    if(!(t.y>=8&&t.y<=P.h-4)) continue;
    if(o.grid.horzLines.visible!==false){
      ctx.strokeStyle=o.grid.horzLines.color; ctx.lineWidth=1;
      ctx.beginPath(); ctx.moveTo(0,Math.round(t.y)+0.5); ctx.lineTo(P.w,Math.round(t.y)+0.5); ctx.stroke(); }
    if(P.axW>0){ ctx.fillStyle=o.layout.textColor;
      ctx.textAlign='right'; ctx.textBaseline='middle';
      ctx.fillText(t.txt, this._w-7, t.y); }
    maxW=Math.max(maxW, ctx.measureText(t.txt).width); }
  if(P.axW>0&&maxW>0) this._axW=clamp(Math.ceil(maxW)+16,MIN_AX_W,MAX_AX_W);
  /* خطوط و برچسب‌های عمودی از تیک‌های زمانِ لنگرشده */
  var tt=this._timeTicks(P,rng);
  ctx.textAlign='center';
  for(var k=0;k<tt.length;k++){ var q=tt[k];
    if(q.x<0||q.x>P.w) continue;
    if(o.grid.vertLines.visible!==false){
      ctx.strokeStyle=o.grid.vertLines.color; ctx.lineWidth=1;
      ctx.beginPath(); ctx.moveTo(Math.round(q.x)+0.5,0); ctx.lineTo(Math.round(q.x)+0.5,P.h); ctx.stroke(); }
    if(P.tH>0){ ctx.fillStyle=o.layout.textColor; ctx.textBaseline='top';
      ctx.fillText(this._lblT(q.t,q.lvl), q.x, H-P.tH+7); } }
  /* خطِ جداییِ محورها */
  ctx.strokeStyle=o.rightPriceScale.borderColor; ctx.lineWidth=1;
  if(P.axW>0){ ctx.beginPath(); ctx.moveTo(P.w+0.5,0); ctx.lineTo(P.w+0.5,H-P.tH); ctx.stroke(); }
  if(P.tH>0){ ctx.beginPath(); ctx.moveTo(0,H-P.tH+0.5); ctx.lineTo(this._w,H-P.tH+0.5); ctx.stroke(); }
};

/* ---------- انواع سری ---------------------------------------------------- */
NQChart.prototype._bw=function(b){ return b>=3? Math.max(1,Math.floor(b*0.7)) : 1; };
NQChart.prototype._visRange=function(rng,len){
  return { i0:clamp(Math.floor(rng.from)-1,0,len-1),
           i1:clamp(Math.ceil(rng.to)+1,0,len-1) };
};
NQChart.prototype._drawSeries=function(ctx,S,P,rng,info){
  var kind=S.kind;
  /* کلیپ به کادرِ پلات — کندل/خط/هیستوگرام هرگز روی محورِ قیمت نمی‌ریزند */
  ctx.save(); ctx.beginPath(); ctx.rect(0,0,P.w,P.h); ctx.clip();
  if(kind==='candles') this._dCandles(ctx,S,P,rng,info);
  else if(kind==='bars') this._dBars(ctx,S,P,rng,info);
  else if(kind==='hist') this._dHist(ctx,S,P,rng,info);
  else this._dLineish(ctx,S,P,rng,info,kind);
  ctx.restore();
  this._chips(ctx,S,P,info);
};
NQChart.prototype._dCandles=function(ctx,S,P,rng,info){
  var b=this._b, o=S.o, d=S.data, bw=this._bw(b);
  var R=this._visRange(rng,d.length);
  for(var i=R.i0;i<=R.i1;i++){ var c=d[i]; if(!c) continue;
    var x=Math.round((i-rng.from)*b+b/2);
    var up=c.close>=c.open;
    var wick=c.wickColor||(up? o.wickUpColor||o.upColor : o.wickDownColor||o.downColor);
    var body=c.color||(up? o.upColor : o.downColor);
    var bord=c.borderColor||(up? o.borderUpColor||o.upColor : o.borderDownColor||o.downColor);
    var yh=info.yOf(c.high), yl=info.yOf(c.low), yo=info.yOf(c.open), yc=info.yOf(c.close);
    ctx.strokeStyle=wick; ctx.lineWidth=1;
    ctx.beginPath(); ctx.moveTo(x+0.5,yh); ctx.lineTo(x+0.5,yl); ctx.stroke();
    var top=Math.round(Math.min(yo,yc)), hh=Math.max(1,Math.round(Math.abs(yc-yo)));
    var rx=Math.round(x-bw/2), rw=Math.max(1,bw);
    if(!alpha0(body)){ ctx.fillStyle=body; ctx.fillRect(rx,top,rw,hh); }
    if(!alpha0(bord)){ ctx.strokeStyle=bord; ctx.lineWidth=1;
      ctx.strokeRect(rx+0.5,top+0.5,Math.max(1,rw-1),Math.max(1,hh-1)); } }
};
NQChart.prototype._dBars=function(ctx,S,P,rng,info){
  var b=this._b, o=S.o, d=S.data, T=Math.max(2,Math.floor(b*0.35));
  var R=this._visRange(rng,d.length);
  for(var i=R.i0;i<=R.i1;i++){ var c=d[i]; if(!c) continue;
    var x=Math.round((i-rng.from)*b+b/2);
    var up=c.close>=c.open;
    ctx.strokeStyle=c.color||(up? o.upColor : o.downColor); ctx.lineWidth=1;
    var yh=info.yOf(c.high), yl=info.yOf(c.low), yo=info.yOf(c.open), yc=info.yOf(c.close);
    ctx.beginPath();
    ctx.moveTo(x+0.5,yh); ctx.lineTo(x+0.5,yl);
    ctx.moveTo(x-T,yo); ctx.lineTo(x+0.5,yo);
    ctx.moveTo(x+0.5,yc); ctx.lineTo(x+1+T,yc);
    ctx.stroke(); }
};
NQChart.prototype._dHist=function(ctx,S,P,rng,info){
  var b=this._b, o=S.o, d=S.data, bw=this._bw(b);
  var R=this._visRange(rng,d.length);
  for(var i=R.i0;i<=R.i1;i++){ var c=d[i]; if(!c||c.value==null) continue;
    var x=Math.round((i-rng.from)*b+b/2);
    var y=info.yOf(c.value);
    ctx.fillStyle=c.color||o.color||'#26a69b';
    ctx.fillRect(Math.round(x-bw/2),y,Math.max(1,bw),Math.max(1,P.h-y)); }
};
NQChart.prototype._dLineish=function(ctx,S,P,rng,info,kind){
  var o=S.o, d=S.data, b=this._b;
  var R=this._visRange(rng,d.length);
  var xs=[], ys=[];
  for(var i=R.i0;i<=R.i1;i++){ var c=d[i];
    if(!c||c.value==null) continue;
    xs.push(Math.round((i-rng.from)*b+b/2)); ys.push(info.yOf(c.value)); }
  if(!xs.length) return;
  ctx.lineWidth=o.lineWidth||3; ctx.lineJoin='round';
  if(o.lineStyle!=null&&o.lineStyle!==LineStyle.Solid) ctx.setLineDash(DASH[o.lineStyle]||[]);
  ctx.strokeStyle=o.color||o.lineColor||'#2196f3';
  if(kind==='area'){
    var top=Math.min.apply(null,ys);
    var g=ctx.createLinearGradient(0,top,0,P.h);
    g.addColorStop(0,o.topColor||'rgba(41,98,255,0.25)');
    g.addColorStop(1,o.bottomColor||'rgba(41,98,255,0.02)');
    ctx.beginPath(); ctx.moveTo(xs[0],ys[0]);
    this._pathSeg(ctx,xs,ys,o);
    ctx.lineTo(xs[xs.length-1],P.h); ctx.lineTo(xs[0],P.h); ctx.closePath();
    ctx.fillStyle=g; ctx.fill();
    ctx.beginPath(); ctx.moveTo(xs[0],ys[0]); this._pathSeg(ctx,xs,ys,o); ctx.stroke();
  } else if(kind==='baseline'){
    var yb=info.yOf(o.baseValue&&o.baseValue.price!=null? o.baseValue.price : 0);
    ctx.save(); ctx.beginPath(); ctx.rect(0,0,P.w,yb); ctx.clip();
    ctx.fillStyle=this._bgrad(ctx,yb,0,o.topFillColor1,o.topFillColor2);
    this._fillAgainst(ctx,xs,ys,yb); ctx.restore();
    ctx.save(); ctx.beginPath(); ctx.rect(0,yb,P.w,P.h-yb); ctx.clip();
    ctx.fillStyle=this._bgrad(ctx,yb,P.h,o.bottomFillColor1,o.bottomFillColor2);
    this._fillAgainst(ctx,xs,ys,yb); ctx.restore();
    this._strokeSplit(ctx,xs,ys,yb,o.topLineColor||'#26a69b',o.bottomLineColor||'#ef5350',o.lineWidth||3);
  } else {
    ctx.beginPath(); ctx.moveTo(xs[0],ys[0]);
    this._pathSeg(ctx,xs,ys,o);
    ctx.stroke(); }
  ctx.setLineDash([]);
  if(o.pointMarkersVisible){ ctx.fillStyle=o.color||o.lineColor||'#2196f3';
    for(var k=0;k<xs.length;k++){ ctx.beginPath(); ctx.arc(xs[k],ys[k],2,0,7); ctx.fill(); } }
};
NQChart.prototype._pathSeg=function(ctx,xs,ys,o){
  if(o.lineType===LineType.WithSteps){
    for(var i=1;i<xs.length;i++){ ctx.lineTo(xs[i],ys[i-1]); ctx.lineTo(xs[i],ys[i]); } }
  else for(var j=1;j<xs.length;j++) ctx.lineTo(xs[j],ys[j]);
};
NQChart.prototype._fillAgainst=function(ctx,xs,ys,yb){
  ctx.beginPath(); ctx.moveTo(xs[0],ys[0]);
  for(var i=1;i<xs.length;i++) ctx.lineTo(xs[i],ys[i]);
  ctx.lineTo(xs[xs.length-1],yb); ctx.lineTo(xs[0],yb); ctx.closePath(); ctx.fill();
};
NQChart.prototype._bgrad=function(ctx,y0,y1,c1,c2){
  var g=ctx.createLinearGradient(0,y0,0,y1);
  g.addColorStop(0,c1||'rgba(38,166,154,0.28)');
  g.addColorStop(1,c2||'rgba(38,166,154,0.03)');
  return g;
};
NQChart.prototype._strokeSplit=function(ctx,xs,ys,yb,cUp,cDn,w){
  function seg(cond){ ctx.beginPath(); var on=false;
    for(var i=0;i<xs.length;i++){
      if(cond(ys[i])){ if(!on){ ctx.moveTo(xs[i],ys[i]); on=true; } else ctx.lineTo(xs[i],ys[i]); }
      else on=false; }
    ctx.stroke(); }
  ctx.lineWidth=w||2;
  ctx.strokeStyle=cUp; seg(function(y){ return y<=yb; });
  ctx.strokeStyle=cDn; seg(function(y){ return y>yb; });
};
/* چیپِ آخرین مقدارِ سری روی محورِ راست (سبک TV) */
NQChart.prototype._chips=function(ctx,S,P,info){
  if(S.o.lastValueVisible===false) return;
  if((S.o.priceScaleId||'right')!=='right'||!S.data.length) return;
  var last=S.data[S.data.length-1]; if(!last) return;
  var v=last.close!=null? last.close : last.value; if(v==null) return;
  var y=info.yOf(v); if(!(y>=0&&y<=P.h)) return;
  var o=S.o, up=last.close!=null&&last.close>=last.open;
  var bg=o.priceLineColor||(last.close!=null?
      (up? o.borderUpColor||o.upColor : o.borderDownColor||o.downColor)
      : (o.color||o.lineColor||'#9598a1'));
  this._chipBox(ctx,P,y,info.fmt(v),bg);
};
NQChart.prototype._chipBox=function(ctx,P,y,txt,bg){
  if(P.axW<1) return;
  var W=this._w;
  ctx.font='600 9px '+this.o.layout.fontFamily;
  var w=Math.ceil(ctx.measureText(txt).width)+10;
  ctx.fillStyle=bg;
  rr(ctx,W-P.axW+1,y-8,Math.min(w,P.axW-2),16,3); ctx.fill();
  ctx.fillStyle=lum(bg)>140? '#131722' : '#fff';
  ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.fillText(txt,W-P.axW/2,y+0.5);
};
/* priceLineها — خطوط سیگنال/پیوت/راهنما با برچسبِ محور */
NQChart.prototype._drawPriceLines=function(ctx,P,infoR){
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(S.o.visible===false||!S._pl.length) continue;
    if((S.o.priceScaleId||'right')!=='right') continue;
    for(var k=0;k<S._pl.length;k++){ var pl=S._pl[k];
      var y=infoR.yOf(pl.price);
      if(!(y>=0&&y<=P.h)) continue;
      ctx.strokeStyle=pl.color; ctx.lineWidth=pl.lineWidth||1;
      if(pl.lineStyle) ctx.setLineDash(DASH[pl.lineStyle]||[]);
      ctx.beginPath(); ctx.moveTo(0,Math.round(y)+0.5); ctx.lineTo(P.w,Math.round(y)+0.5); ctx.stroke();
      ctx.setLineDash([]);
      if(pl.axisLabelVisible!==false)
        this._chipBox(ctx,P,y,(pl.title? pl.title+' ':'')+infoR.fmt(pl.price),pl.color); } }
};
/* مارکرها — دایره‌های بالای/پایینِ کندل (PSAR) */
NQChart.prototype._drawMarkers=function(ctx,P,rng,infoR){
  var S=this._prim(); if(!S||!S._mk||!S._mk.length) return;
  var b=this._b, d=S.data, r=clamp(b*0.35,3,6);
  for(var i=0;i<S._mk.length;i++){ var m=S._mk[i];
    var idx=this._idxOfTime(m.time); if(idx<0) continue;
    var x=(idx-rng.from)*b+b/2;
    if(x<-r||x>P.w+r) continue;
    var c=d[idx]; if(!c) continue;
    var y=m.position==='belowBar'? infoR.yOf(c.low)+r+3 : infoR.yOf(c.high)-r-3;
    ctx.fillStyle=m.color||'#9598a1';
    ctx.beginPath(); ctx.arc(Math.round(x),Math.round(y),r,0,7); ctx.fill(); }
};
/* کراس‌هیر — خطوطِ خط‌چین + برچسبِ قیمت/زمان + نقطه روی سری‌های خطی */
NQChart.prototype._drawCross=function(ctx,P,rng,infoR){
  var cr=this._cross; if(!cr) return;
  var ch=this.o.crosshair;
  if(cr.x>=0&&cr.x<=P.w&&ch.vertLine.visible!==false){
    var v=ch.vertLine;
    ctx.strokeStyle=v.color; ctx.lineWidth=v.width||1;
    ctx.setLineDash(DASH[v.style]||[]);
    ctx.beginPath(); ctx.moveTo(Math.round(cr.x)+0.5,0); ctx.lineTo(Math.round(cr.x)+0.5,P.h); ctx.stroke();
    ctx.setLineDash([]);
    if(v.labelVisible!==false&&P.tH>0&&cr.t!=null){
      var txt=this._lblT(cr.t,this._lvl(cr.t));
      ctx.font='600 9px '+this.o.layout.fontFamily;
      var w=Math.ceil(ctx.measureText(txt).width)+12;
      var x0=clamp(cr.x-w/2,0,this._w-w);
      ctx.fillStyle=v.labelBackgroundColor;
      rr(ctx,x0,this._h-P.tH+2,w,P.tH-4,3); ctx.fill();
      ctx.fillStyle=lum(v.labelBackgroundColor)>140? '#131722' : '#fff';
      ctx.textAlign='center'; ctx.textBaseline='middle';
      ctx.fillText(txt,x0+w/2,this._h-P.tH/2); } }
  if(cr.y>=0&&cr.y<=P.h&&ch.horzLine.visible!==false){
    var hz=ch.horzLine;
    ctx.strokeStyle=hz.color; ctx.lineWidth=hz.width||1;
    ctx.setLineDash(DASH[hz.style]||[]);
    ctx.beginPath(); ctx.moveTo(0,Math.round(cr.y)+0.5); ctx.lineTo(P.w,Math.round(cr.y)+0.5); ctx.stroke();
    ctx.setLineDash([]);
    if(hz.labelVisible!==false&&P.axW>0){
      var pv=infoR.priceAt(cr.y);
      this._chipBox(ctx,P,cr.y,infoR.fmt(pv),hz.labelBackgroundColor); } }
  if(cr.t!=null){
    for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
      if(S.kind!=='line'&&S.kind!=='area'&&S.kind!=='baseline') continue;
      if(S.o.visible===false||S.o.crosshairMarkerVisible===false||!S.data.length) continue;
      var idx=this._idxOfTime(cr.t);
      if(idx<0||idx>=S.data.length) continue;
      var c=S.data[idx]; if(!c||c.value==null) continue;
      var sid=S.o.priceScaleId||'right';
      var info=(sid==='right')? infoR : this._scaleInfo(sid,P,rng);
      var xx=(idx-rng.from)*this._b+this._b/2;
      if(xx<0||xx>P.w) continue;
      ctx.fillStyle=S.o.color||'#2196f3';
      ctx.beginPath(); ctx.arc(xx,info.yOf(c.value),3,0,7); ctx.fill();
      ctx.strokeStyle='#0e1117'; ctx.lineWidth=1; ctx.stroke(); } }
};

/* ==========================================================================
   API عمومی — عیناً همان‌که اپ استفاده می‌کند
   ========================================================================== */
NQChart.prototype.timeScale=function(){
  var self=this;
  return {
    getVisibleLogicalRange:function(){ if(!self._n()) return null;
      var r=self._rangeNow(); return {from:r.from,to:r.to}; },
    setVisibleLogicalRange:function(r){ var P=self._plot();
      if(!r||!(r.to>r.from)) return;
      self._b=clamp(P.w/(r.to-r.from),0.2,200);
      self._from=r.from;
      var n=self._n(), ro=self.o.timeScale.rightOffset||0;
      self._pinRight=n>0&&(r.to>=n-1+ro-0.51);
      self._dirty=true; self._needRange=true; },
    logicalToCoordinate:function(li){ var P=self._plot();
      var x=(li-self._from)*self._b;
      return (x<-self._b||x>P.w+self._b)? null : x; },
    coordinateToLogical:function(x){ var P=self._plot();
      if(x<0||x>P.w||!self._n()) return null;
      return self._from+x/self._b; },
    coordinateToTime:function(x){ if(!self._n()) return null;
      var li=Math.round(self._from+x/self._b);
      var S=self._prim();
      return (li>=0&&li<S.data.length)? S.data[li].time : null; },
    timeToCoordinate:function(t){ var i=self._idxOfTime(t); if(i<0) return null;
      var P=self._plot(); var x=(i-self._from)*self._b;
      return (x<-self._b||x>P.w+self._b)? null : x; },
    width:function(){ return self._plot().w; },
    fitContent:function(){ var n=self._n(); if(!n) return;
      var P=self._plot();
      self._b=clamp(P.w/Math.max(4,n),MIN_B,MAX_B);
      self._from=-0.5; self._pinRight=false;
      self._dirty=true; self._needRange=true; },
    scrollToRealTime:function(){ self._toRight(); self._dirty=true; self._needRange=true; },
    applyOptions:function(p){ merge(self.o.timeScale,p||{}); self._dirty=true; },
    subscribeVisibleLogicalRangeChange:function(cb){ self._cbR.push(cb); }
  };
};
NQChart.prototype.priceScale=function(id){
  id=id||'right';
  if(!this._sc[id]) this._sc[id]={margins:{top:0.2,bottom:0.1},mode:0};
  var sc=this._sc[id], self=this;
  return { applyOptions:function(p){ merge(sc,p||{}); self._dirty=true; } };
};
NQChart.prototype.applyOptions=function(p){
  var tv=this.o.timeScale.visible;
  merge(this.o,p||{});
  this._dirty=true;
  if(this.o.timeScale.visible!==tv&&this._pinRight) this._toRight();
};
NQChart.prototype.subscribeCrosshairMove=function(cb){ this._cbC.push(cb); };
NQChart.prototype.subscribeClick=function(cb){ this._cbK.push(cb); };
NQChart.prototype.setCrosshairPosition=function(price,t,series){
  var i=this._idxOfTime(t); if(i<0) return;
  var x=(i-this._from)*this._b;
  var y=series? series.priceToCoordinate(price) : null;
  if(y==null) return;
  this._cross={x:x,y:y,t:t,li:i};
  this._dirty=true;
  this._fireCross(this._mkParam(x,y,i,t));
};
NQChart.prototype.clearCrosshairPosition=function(){
  if(this._cross){ this._cross=null; this._dirty=true; this._fireCross({}); } };
NQChart.prototype.removeSeries=function(S){
  var i=this._ser.indexOf(S);
  if(i>=0) this._ser.splice(i,1);
  this._dirty=true;
};
NQChart.prototype.takeScreenshot=function(){
  this._dirty=false; this.draw();
  var c=document.createElement('canvas');
  c.width=this.cv.width; c.height=this.cv.height;
  c.getContext('2d').drawImage(this.cv,0,0);
  return c;
};
NQChart.prototype.remove=function(){
  this._dead=true;
  if(this._ro) this._ro.disconnect();
  try{ this.cv.remove(); }catch(e){}
};
NQChart.prototype._mkParam=function(x,y,li,t){
  var param={ time:t!=null? t : undefined, logical:this._from+x/this._b,
    point:{x:x,y:y}, seriesData:new Map() };
  for(var i=0;i<this._ser.length;i++){ var S=this._ser[i];
    if(!S.data.length) continue;
    var d=S.data[clamp(Math.round(li),0,S.data.length-1)];
    if(!d) continue;
    var e={time:d.time};
    if(d.close!=null){ e.open=d.open; e.high=d.high; e.low=d.low; e.close=d.close; }
    if(d.value!=null) e.value=d.value;
    param.seriesData.set(S,e); }
  return param;
};
NQChart.prototype._fireCross=function(p){
  for(var i=0;i<this._cbC.length;i++){ try{ this._cbC[i](p); }catch(e){} } };

/* ---------- ساختِ سری‌ها ------------------------------------------------- */
NQChart.prototype._addSeries=function(kind,opts){
  var o=opts||{};
  var S={kind:kind,o:o,data:[],_pl:[],_mk:[]};
  var self=this;
  S.setData=function(d){ S.data=(d||[]).slice();   /* کپی — آرایه‌ی caller دست‌نخورده */
    if(self._pinRight&&self._n()>0) self._toRight();   /* لبه‌ی زنده — دنبالِ داده */
    self._dirty=true; self._needRange=true; };
  S.update=function(bar){ var d=S.data;
    if(!d.length) d.push(bar);
    else{ var last=d[d.length-1];
      if(bar.time===last.time) d[d.length-1]=bar;
      else if(bar.time>last.time){ d.push(bar); if(self._pinRight) self._from+=1; }
      else for(var i=d.length-1;i>=0;i--){ if(d[i].time===bar.time){ d[i]=bar; break; } } }
    self._dirty=true; };
  S.applyOptions=function(p){ merge(S.o,p||{}); self._dirty=true; };
  S.priceToCoordinate=function(p){ var rng=self._rangeNow(), P=self._plot();
    var sid=S.o.priceScaleId||'right';
    var info=(sid==='right'&&self._infoR)? self._infoR : self._scaleInfo(sid,P,rng);
    return info.yOf(p); };
  S.coordinateToPrice=function(y){ var rng=self._rangeNow(), P=self._plot();
    var sid=S.o.priceScaleId||'right';
    var info=(sid==='right'&&self._infoR)? self._infoR : self._scaleInfo(sid,P,rng);
    return info.priceAt(y); };
  S.setMarkers=function(m){ S._mk=m||[]; self._dirty=true; };
  S.createPriceLine=function(p){
    var pl=Object.assign({price:0,color:'#9598a1',lineWidth:1,lineStyle:LineStyle.Dashed,
      axisLabelVisible:true,title:''},p||{});
    S._pl.push(pl); self._dirty=true; return pl; };
  S.removePriceLine=function(pl){ var i=S._pl.indexOf(pl);
    if(i>=0) S._pl.splice(i,1); self._dirty=true; };
  S.priceScale=function(){ return self.priceScale(S.o.priceScaleId||'right'); };
  this._ser.push(S);
  this._dirty=true;
  return S;
};
NQChart.prototype.addCandlestickSeries=function(o){
  return this._addSeries('candles',merge({upColor:'#26a69b',downColor:'#ef5350',
    borderUpColor:'#26a69b',borderDownColor:'#ef5350',
    wickUpColor:'#26a69b',wickDownColor:'#ef5350',
    priceLineVisible:true,lastValueVisible:true},o||{})); };
NQChart.prototype.addBarSeries=function(o){
  return this._addSeries('bars',merge({upColor:'#26a69b',downColor:'#ef5350',
    priceLineVisible:true,lastValueVisible:true},o||{})); };
NQChart.prototype.addLineSeries=function(o){
  return this._addSeries('line',merge({color:'#2196f3',lineWidth:3,
    lineType:LineType.Simple,lineStyle:LineStyle.Solid,
    pointMarkersVisible:false,crosshairMarkerVisible:true,
    priceLineVisible:true,lastValueVisible:true},o||{})); };
NQChart.prototype.addAreaSeries=function(o){
  return this._addSeries('area',merge({lineColor:'#2196f3',lineWidth:3,
    topColor:'rgba(41,98,255,0.28)',bottomColor:'rgba(41,98,255,0.02)',
    priceLineVisible:true,lastValueVisible:true},o||{})); };
NQChart.prototype.addBaselineSeries=function(o){
  return this._addSeries('baseline',merge({baseValue:{type:'price',price:0},
    topLineColor:'#26a69b',topFillColor1:'rgba(38,166,154,0.28)',topFillColor2:'rgba(38,166,154,0.05)',
    bottomLineColor:'#ef5350',bottomFillColor1:'rgba(239,83,80,0.05)',bottomFillColor2:'rgba(239,83,80,0.28)',
    lineWidth:3,priceLineVisible:true,lastValueVisible:true},o||{})); };
NQChart.prototype.addHistogramSeries=function(o){
  return this._addSeries('hist',merge({color:'#26a69b',
    priceLineVisible:false,lastValueVisible:false},o||{})); };

/* ==========================================================================
   تعامل‌ها — پن · زوم با چرخ/پینچ · درگِ محورِ زمان · اینرسی · کراس‌هیر
   ========================================================================== */
NQChart.prototype._pos=function(e){
  var r=this.cv.getBoundingClientRect();
  return {x:e.clientX-r.left, y:e.clientY-r.top};
};
NQChart.prototype._ids=function(){ var out=[];
  this._pts.forEach(function(v,k){ out.push(k); }); return out; };
NQChart.prototype._pdown=function(e){
  if(e.pointerType==='mouse'&&e.button!==0) return;
  var p=this._pos(e), P=this._plot();
  this._pts.set(e.pointerId,p);
  try{ this.cv.setPointerCapture(e.pointerId); }catch(err){}
  if(this._pts.size>=2){
    var ids=this._ids();
    var a=this._pts.get(ids[0]), b2=this._pts.get(ids[1]);
    this._mode='pinch';
    this._pin={ d:Math.max(8,Math.abs(a.x-b2.x)+Math.abs(a.y-b2.y)),
      mx:(a.x+b2.x)/2, from0:this._from, b0:this._b };
    this._cross=null;
    return; }
  if(p.y>P.h&&P.tH>0){                    /* درگِ محورِ زمان = زومِ افقی */
    this._mode='tax'; this._tx0=p.x; this._tb0=this._b;
    this._to0=this._from+P.w/this._b;
    this._cross=null;
    return; }
  if(p.x>P.w){                            /* درگِ محورِ قیمت = زومِ عمودی (سبکِ TV) */
    this._mode='pax'; this._py0=p.y;
    this._m0={top:this._sc.right.margins.top, bottom:this._sc.right.margins.bottom};
    this._cross=null;
    return; }
  this._mode='pan';
  this._px0=p.x; this._from0=this._from;
  this._vx=0; this._ltx=performance.now(); this._lx=p.x;
};
NQChart.prototype._pmove=function(e){
  var p=this._pos(e), P=this._plot();
  if(this._mode==='pinch'){
    if(this._pts.has(e.pointerId)) this._pts.set(e.pointerId,p);
    var ids=this._ids();
    if(ids.length<2) return;
    var a=this._pts.get(ids[0]), b2=this._pts.get(ids[1]);
    var d=Math.max(8,Math.abs(a.x-b2.x)+Math.abs(a.y-b2.y));
    var mx=(a.x+b2.x)/2;
    var bNew=clamp(this._pin.b0*d/this._pin.d,MIN_B,MAX_B);
    var liM=this._pin.from0+this._pin.mx/this._pin.b0;
    this._b=bNew;
    this._from=liM-mx/bNew-(mx-this._pin.mx)/bNew;
    this._clamp(); this._dirty=true; this._needRange=true;
    return; }
  if(this._mode==='tax'){
    var bNew2=clamp(this._tb0*Math.exp((p.x-this._tx0)/240),MIN_B,MAX_B);
    this._b=bNew2;
    this._from=this._to0-P.w/bNew2;
    this._dirty=true; this._needRange=true;
    return; }
  if(this._mode==='pax'){                 /* بالا=کشیدن (زومِ داخل) · پایین=فشردن (زومِ بیرون) */
    this._zoomY(Math.exp((p.y-this._py0)/240));
    return; }
  if(this._mode==='pan'){
    var dx=p.x-this._px0;
    this._from=this._from0-dx/this._b;
    this._clamp(); this._dirty=true; this._needRange=true;
    var now=performance.now(), dt=now-this._ltx;
    if(dt>0){ var v=(p.x-this._lx)/dt; this._vx=this._vx*0.75+v*0.25; }
    this._ltx=now; this._lx=p.x;
    return; }
  if(e.target===this.cv&&p.x>=0&&p.x<=P.w&&p.y>=0&&p.y<=P.h) this._crossAt(p.x,p.y);
  else if(this._cross){ this._cross=null; this._dirty=true; this._fireCross({}); }
};
NQChart.prototype._pup=function(e){
  this._pts.delete(e.pointerId);
  if(this._mode==='pan'&&Math.abs(this._vx)>0.04) this._inertia();
  if(this._mode==='pinch'&&this._pts.size===1){
    var ids=this._ids();
    var p=this._pts.get(ids[0]);
    this._mode='pan';
    this._px0=p.x; this._from0=this._from;
    this._vx=0; this._ltx=performance.now(); this._lx=p.x;
    return; }
  this._mode=null;
};
NQChart.prototype._inertia=function(){
  var self=this;
  function gl(){ if(self._dead||self._mode) return;
    self._from-=self._vx*16/self._b;
    self._vx*=0.94;
    self._clamp(); self._dirty=true; self._needRange=true;
    if(Math.abs(self._vx)>0.01) requestAnimationFrame(gl); }
  requestAnimationFrame(gl);
};
NQChart.prototype._pleave=function(){
  if(!this._mode&&this._cross){ this._cross=null; this._dirty=true; this._fireCross({}); } };
NQChart.prototype._crossAt=function(x,y){
  var n=this._n(); if(!n) return;
  var li=clamp(Math.round(this._from+x/this._b),0,n-1);
  var S=this._prim();
  var t=S.data[li]? S.data[li].time : null;
  var xi=(li-this._from)*this._b;
  this._cross={x:xi,y:y,t:t,li:li};
  this._dirty=true;
  this._fireCross(this._mkParam(xi,y,li,t));
};
/* زومِ عمودیِ امن — مجموعِ حاشیه‌ها هرگز از ۰٫۷۵ نمی‌گذرد تا فضایِ پلات هرگز
   جمع/وارونه نشود (باگِ واقعی: چرخِ پیاپی روی محور، محورِ قیمت را می‌خواباند) */
NQChart.prototype._zoomY=function(g){
  var sc=this._sc.right;
  var top=clamp(sc.margins.top*g,0.01,0.55), bot=clamp(sc.margins.bottom*g,0.01,0.70);
  if(top+bot>0.75){ var s=0.75/(top+bot); top*=s; bot*=s; }
  sc.margins.top=top; sc.margins.bottom=bot; this._dirty=true; };
NQChart.prototype._wheel=function(e){
  var p=this._pos(e), P=this._plot();
  var dy=e.deltaY;
  if(e.deltaMode===1) dy*=33; else if(e.deltaMode===2) dy*=300;
  if(p.x>P.w){                            /* چرخ روی محورِ قیمت = زومِ عمودی — بالا=داخل */
    this._zoomY(Math.exp(clamp(dy,-600,600)*0.0012));
    e.preventDefault(); e.stopPropagation();
    return; }
  /* شیفتی یا سوایپِ افقیِ ترک‌پد = پنِ افقی — مانورِ بیشتر با غلتک */
  var ax=Math.abs(e.deltaX||0), ay=Math.abs(dy);
  if(e.shiftKey||(ax>ay&&ax>2)){
    var dxp=e.shiftKey? dy : e.deltaX;
    if(e.deltaMode===1) dxp*=33; else if(e.deltaMode===2) dxp*=300;
    this._from-=dxp/this._b;
    this._clamp(); this._dirty=true; this._needRange=true;
    e.preventDefault(); e.stopPropagation();
    return; }
  /* ctrl+چرخ (ژستِ پینچِ ترک‌پد) = زومِ قوی‌تر */
  var f=Math.exp(-clamp(dy,-600,600)*(e.ctrlKey?0.0028:0.0016));
  var b2=clamp(this._b*f,MIN_B,MAX_B);
  if(p.x<=P.w){ var li=this._from+p.x/this._b;
    this._b=b2; this._from=li-p.x/b2; }
  else this._b=b2;
  this._clamp(); this._dirty=true; this._needRange=true;
  e.preventDefault(); e.stopPropagation();
};
NQChart.prototype._dbl=function(e){
  var p=this._pos(e), P=this._plot();
  if(p.x>P.w){                            /* دابل‌کلیک روی محورِ قیمت = بازنشانیِ زومِ عمودی */
    var sc4=this._sc.right;
    sc4.margins.top=this._mDef.top; sc4.margins.bottom=this._mDef.bottom;
    this._dirty=true;
    e.preventDefault();
    return; }
};
NQChart.prototype._click=function(e){
  var p=this._pos(e), P=this._plot();
  if(p.x>P.w||p.y>P.h) return;
  var n=this._n(); if(!n) return;
  var li=clamp(Math.round(this._from+p.x/this._b),0,n-1);
  var S=this._prim();
  var t=S.data[li]? S.data[li].time : null;
  var x=(li-this._from)*this._b;
  for(var i=0;i<this._cbK.length;i++){ try{ this._cbK[i](this._mkParam(x,p.y,li,t)); }catch(err){} }
};
/* حلقه‌ی رسم — فقط وقتی کثیف است، رویدادِ رنج را هم یک‌بار در فریم می‌دهد */
NQChart.prototype._loop=function(){
  var self=this;
  function frame(){ if(self._dead) return;
    if(self._dirty){ self._dirty=false; self.draw();
      if(self._needRange){ self._needRange=false;
        for(var i=0;i<self._cbR.length;i++){ try{ self._cbR[i](self._rangeNow()); }catch(e){} } } }
    requestAnimationFrame(frame); }
  requestAnimationFrame(frame);
};

/* ---------- خروجیِ سراسری — همان نشانیِ قبلی ----------------------------- */
global.LightweightCharts={
  version:'NQChart 1.0 — موتورِ چارتِ خودمان (نورث‌من‌کانت)',
  createChart:function(el,opts){ return new NQChart(el,opts); },
  CrosshairMode:CrosshairMode,
  LineStyle:LineStyle,
  LineType:LineType,
  PriceScaleMode:PriceScaleMode
};
})(typeof window!=='undefined'? window : this);

