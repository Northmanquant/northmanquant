#!/usr/bin/env node
/* scripts/test_nq_engine.js — دودی‌تستِ موتورِ NQChart در node (بدونِ مرورگر)
اجرا: node scripts/test_nq_engine.js
با قلابیِ DOM/Canvas، چارت را می‌سازد، همه‌ی APIهایی که اپ استفاده می‌کند را
صدا می‌زند و در سه مودِ مقیاس (نرمال/لگ/درصد) رندر می‌کند — هر خطایِ ران‌تایم اینجا لو می‌رود. */
'use strict';
const fs = require('fs');
const path = require('path');

/* ---------- قلابیِ DOM/Canvas ------------------------------------------- */
function makeCtx() {
  const grad = { addColorStop() {} };
  return new Proxy({}, {
    get(t, k) {
      if (k === 'measureText') return () => ({ width: 42 });
      if (k === 'createLinearGradient') return () => grad;
      if (k in t) return t[k];
      return () => {};
    },
    set(t, k, v) { t[k] = v; return true; }
  });
}
function makeEl() {
  return {
    tag: 'div', style: {}, children: [], parentNode: null,
    clientWidth: 800, clientHeight: 450, width: 0, height: 0,
    appendChild(c) { this.children.push(c); c.parentNode = this; },
    remove() {}, addEventListener() {}, removeEventListener() {},
    setPointerCapture() {}, releasePointerCapture() {},
    getBoundingClientRect() { return { left: 0, top: 0, width: 800, height: 450 }; },
    getContext() { if (!this._ctx) this._ctx = makeCtx(); return this._ctx; }
  };
}
global.window = {
  devicePixelRatio: 1,
  ResizeObserver: class { observe() {} disconnect() {} },
  _frames: []
};
global.document = { createElement() { return makeEl(); } };
global.performance = { now: () => Date.now() };
global.requestAnimationFrame = cb => { global.window._frames.push(cb); return 1; };
function pump(n) { for (let i = 0; i < (n || 3); i++) { const f = global.window._frames.splice(0); f.forEach(cb => cb()); } }

/* ---------- بارگذاریِ موتور ---------------------------------------------- */
const ROOT = path.join(__dirname, '..');
require(path.join(ROOT, 'assets', 'nq-chart.js'));
const LC = global.window.LightweightCharts;
if (!LC || !LC.createChart) { console.log('✗ موتور بارگذاری نشد'); process.exit(1); }
console.log('✓ موتور بارگذاری شد — ' + LC.version);

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { pass++; }
  else { fail++; console.log('✗ ' + msg); }
}
function near(a, b, msg) { ok(Math.abs(a - b) < 1e-4, msg + ' (' + a + ' ≠ ' + b + ')'); }

/* ---------- داده‌ی مصنوعی ------------------------------------------------ */
function rows(n) {
  const out = []; let p = 100;
  for (let i = 0; i < n; i++) {
    const o = p, c = p + Math.sin(i / 7) * 3 + (i % 5) * 0.2;
    const h = Math.max(o, c) + 1.5, l = Math.min(o, c) - 1.5;
    out.push({ time: 1700000000 + i * 3600, open: o, high: h, low: l, close: c });
    p = c;
  }
  return out;
}
const D = rows(300);

/* ---------- ساختِ چارت و سری‌ها ------------------------------------------ */
const chart = LC.createChart(makeEl(), {
  autoSize: true,
  layout: { background: { type: 'solid', color: '#0e1117' }, textColor: '#b2b5be', fontFamily: 'monospace', fontSize: 10 },
  grid: { vertLines: { color: 'rgba(148,163,184,0.07)' }, horzLines: { color: 'rgba(148,163,184,0.07)' } },
  rightPriceScale: { borderColor: 'rgba(148,163,184,0.18)', entireTextOnly: true, scaleMargins: { top: 0.05, bottom: 0.2 } },
  timeScale: { borderColor: 'rgba(148,163,184,0.18)', timeVisible: true, secondsVisible: false, rightOffset: 4 },
  crosshair: { mode: LC.CrosshairMode.Normal,
    vertLine: { color: '#888', width: 1, style: LC.LineStyle.LargeDashed, labelBackgroundColor: '#1f2a3d' },
    horzLine: { color: '#888', width: 1, style: LC.LineStyle.LargeDashed, labelBackgroundColor: '#1f2a3d' } },
  localization: { priceFormatter: p => p.toFixed(2) },
  watermark: { visible: true, text: 'BTC-USDT', fontSize: 40, color: 'rgba(148,163,184,0.05)', fontFamily: 'monospace', fontStyle: '' }
});
const main = chart.addCandlestickSeries({
  upColor: '#26a69a', downColor: '#ef5350', borderUpColor: '#26a69a', borderDownColor: '#ef5350',
  wickUpColor: '#26a69a', wickDownColor: '#ef5350',
  priceFormat: { type: 'price', precision: 2, minMove: 0.01 },
  priceLineColor: 'rgba(148,163,184,0.6)', priceLineStyle: 0
});
main.setData(D);
const vol = chart.addHistogramSeries({ priceScaleId: 'vol', priceFormat: { type: 'volume' }, priceLineVisible: false, lastValueVisible: false });
vol.setData(D.map(d => ({ time: d.time, value: 100 + (d.close % 50), color: 'rgba(38,166,154,0.5)' })));
chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
const ema = chart.addLineSeries({ color: '#f59e0b', lineWidth: 2, priceLineVisible: false, lastValueVisible: false, visible: false });
ema.setData(D.map(d => ({ time: d.time, value: d.close * 0.98 })));
ema.applyOptions({ visible: true });
const guide = main.createPriceLine({ price: 105, color: '#f59e0b', lineWidth: 1, lineStyle: LC.LineStyle.Dashed, axisLabelVisible: true, title: 'هدف' });
main.setMarkers([{ time: D[50].time, position: 'aboveBar', color: '#ef5350', shape: 'circle' },
                 { time: D[60].time, position: 'belowBar', color: '#26a69a', shape: 'circle' }]);
pump(3);
console.log('✓ چارت + ۳ سری + priceLine + مارکر ساخته و رندر شد');

/* ---------- رنج و تبدیل‌ها ------------------------------------------------ */
const r0 = chart.timeScale().getVisibleLogicalRange();
ok(r0 && r0.to > r0.from, 'رنجِ اولیه معتبر است');
chart.timeScale().setVisibleLogicalRange({ from: 100, to: 300 });
const r1 = chart.timeScale().getVisibleLogicalRange();
near(r1.from, 100, 'setVisibleLogicalRange — from');
near(r1.to, 300, 'setVisibleLogicalRange — to');
const x = chart.timeScale().logicalToCoordinate(150);
ok(x !== null && x > 0, 'logicalToCoordinate');
const li = chart.timeScale().coordinateToLogical(x);
near(li, 150, 'coordinateToLogical');
const t = chart.timeScale().coordinateToTime(x);
ok(t === D[150].time, 'coordinateToTime');
const x2 = chart.timeScale().timeToCoordinate(t);
near(x2, x, 'timeToCoordinate');
ok(chart.timeScale().width() > 0, 'timeScale.width');
ok(chart.timeScale().logicalToCoordinate(-9999) === null, 'logicalToCoordinate خارج از دید = null');
ok(chart.timeScale().coordinateToLogical(-5) === null, 'coordinateToLogical خارج از دید = null');

/* قیمت ↔ y */
const pMid = (D[150].high + D[150].low) / 2;
const y = main.priceToCoordinate(pMid);
ok(y !== null && y > 0 && y < 450, 'priceToCoordinate');
near(main.coordinateToPrice(y), pMid, 'coordinateToPrice roundtrip');

/* ---------- کراس‌هیر ------------------------------------------------------ */
let param = null;
chart.subscribeCrosshairMove(p => { param = p; });
chart.setCrosshairPosition(pMid, D[150].time, main);
ok(param && param.time === D[150].time, 'setCrosshairPosition → time');
ok(param && param.seriesData && param.seriesData.get(main) && param.seriesData.get(main).close === D[150].close, 'seriesData.get(mainSeries).close');
ok(param && param.point && param.point.x != null && param.point.y != null, 'param.point');
chart.clearCrosshairPosition();
ok(param && param.time === undefined, 'clearCrosshairPosition → param خالی');
pump(3);

/* ---------- update و رویدادِ رنج ------------------------------------------ */
let rangeEvents = 0;
chart.timeScale().subscribeVisibleLogicalRangeChange(() => { rangeEvents++; });
main.update({ time: D[299].time, open: 1, high: 2, low: 0.5, close: 1.5 });
main.update({ time: D[299].time + 3600, open: 1.5, high: 2, low: 1, close: 1.8 });
chart.timeScale().setVisibleLogicalRange({ from: 120, to: 299 });
pump(3);
ok(rangeEvents > 0, 'subscribeVisibleLogicalRangeChange fire شد');
ok(main.data.length === D.length + 1, 'update کندلِ جدید اضافه کرد');
ok(D.length === 300, 'آرایه‌ی داده‌ی caller با setData/update دست‌نخورده ماند');

/* ---------- سه مودِ مقیاس — رندرِ کامل ------------------------------------ */
const rPrev = chart.timeScale().getVisibleLogicalRange();
chart.priceScale('right').applyOptions({ mode: LC.PriceScaleMode.Percentage });
pump(3);
const yPct = main.priceToCoordinate(pMid);
ok(yPct !== null && yPct > 0 && yPct < 450, 'مودِ درصدی — priceToCoordinate');
chart.priceScale('right').applyOptions({ mode: LC.PriceScaleMode.Logarithmic });
pump(3);
ok(main.priceToCoordinate(D[0].close) !== null, 'مودِ لگاریتمی — رندر');
chart.priceScale('right').applyOptions({ mode: LC.PriceScaleMode.Normal });
chart.timeScale().setVisibleLogicalRange(rPrev);
pump(3);

/* انواعِ سریِ دیگر */
const st = chart.addLineSeries({ color: '#2962ff', lineWidth: 2, lineType: LC.LineType.WithSteps });
st.setData(D.map(d => ({ time: d.time, value: d.close * 1.02 })));
const ar = chart.addAreaSeries({ lineColor: '#2962ff', topColor: 'rgba(41,98,255,0.25)', bottomColor: 'rgba(41,98,255,0.02)', lineWidth: 2 });
ar.setData(D.map(d => ({ time: d.time, value: d.close * 0.95 })));
const bl = chart.addBaselineSeries({ baseValue: { type: 'price', price: D[0].close }, lineWidth: 2 });
bl.setData(D.map(d => ({ time: d.time, value: d.close * 0.97 })));
const br = chart.addBarSeries({ upColor: '#26a69a', downColor: '#ef5350' });
br.setData(D);
pump(4);
console.log('✓ سه مودِ مقیاس + خطِ پله‌ای/ناحیه/بیس‌لاین/میله‌ای رندر شد');

/* fitContent / scrollToRealTime / axis hide / screenshot / remove */
chart.timeScale().fitContent(); pump(2);
chart.timeScale().scrollToRealTime(); pump(2);
ok(Math.abs(chart.timeScale().getVisibleLogicalRange().to - (301 - 1 + 4)) < 4, 'scrollToRealTime — لبه‌ی زنده');
chart.applyOptions({ timeScale: { visible: false } }); pump(2);
chart.applyOptions({ timeScale: { visible: true } }); pump(2);
const shot = chart.takeScreenshot();
ok(shot && shot.width > 0 && shot.height > 0, 'takeScreenshot');
chart.removeSeries(vol); pump(2);
chart.removeSeries(br); pump(2);
chart.remove();
ok(true, 'fitContent · scrollToRealTime · پنهان‌سازیِ محور · removeSeries · remove');

/* ---------------- خلاصه --------------------------------------------------- */
console.log('---');
console.log(fail === 0
  ? '✅ NQChart پاس شد — ' + pass + ' چک سبز، بدونِ خطا'
  : '✗ ' + fail + ' چکِ قرمز از ' + (pass + fail));
process.exit(fail === 0 ? 0 : 1);
