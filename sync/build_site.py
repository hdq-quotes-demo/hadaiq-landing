#!/usr/bin/env python3
"""Rebuild the Hadaiq landing page from the live Hadaiq store.

Scrapes hadayiqs.com (sitemap -> product pages), reuses the images already in
site/assets/img, and regenerates site/index.html with the same builder the
page was designed with. Exits non-zero instead of publishing a thin page.
"""
import json
import os
import re
import shutil
import sys
import urllib.parse
import urllib.request
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get("SITE_DIR", os.path.join(os.path.dirname(HERE), "site"))
SRC = SITE
OUT = SITE
PRODUCTS = os.path.join(HERE, "products.json")
WA = "201009891335"
BASE = "https://hadayiqs.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
IMG_DIR = os.path.join(SITE, "assets", "img")
BEST_FILE = os.path.join(HERE, "best.json")
MIN_PRODUCTS = int(os.environ.get("MIN_PRODUCTS", "120"))

CSS = r"""
:root{
  --green:#12733f;--green-d:#0b5730;--green-x:#083f23;--green-l:#eaf5ec;--green-l2:#f3f9f4;
  --yellow:#ffc61a;--yellow-d:#f0b200;--ink:#14251b;--muted:#5d6f64;--line:#e3ece5;--bg:#ffffff;--wa:#25d366;
  --radius:20px;--shadow:0 10px 30px rgba(18,75,45,.10);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
#top,#cats,#best,#products,#faq,#contact{scroll-margin-top:74px}
body{margin:0;background:var(--bg);color:var(--ink);overflow-x:clip;
  font-family:"Tajawal","Noto Kufi Arabic","Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;
  line-height:1.7;font-size:16px}
img{max-width:100%;display:block}
a{color:inherit;text-decoration:none}
button{font:inherit}
.wrap{max-width:1180px;margin:0 auto;padding:0 16px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}

/* ---------- header ---------- */
.hdr{position:sticky;top:0;z-index:60;background:#fff;box-shadow:0 2px 14px rgba(16,60,36,.08)}
.hdr-in{display:flex;align-items:center;gap:10px;height:64px}
.brand{display:flex;align-items:center;gap:9px;min-width:0;cursor:pointer;-webkit-tap-highlight-color:transparent}
.flogo{display:block;flex:0 0 auto;cursor:pointer;-webkit-tap-highlight-color:transparent}
.brand img,.flogo img{transition:transform .15s ease}
.brand:hover img,.flogo:hover img,.brand:active img,.flogo:active img{transform:scale(1.05)}
.brand img{width:42px;height:42px;border-radius:12px;object-fit:cover;flex:0 0 auto}
.brand b{display:block;font-size:17px;line-height:1.2;color:var(--green-d);white-space:nowrap}
.brand span{display:block;font-size:10.5px;color:var(--muted);line-height:1.3;white-space:nowrap}
.nav{display:none;align-items:center;gap:22px;margin-inline-start:auto}
.nav a{font-size:14.5px;font-weight:600;color:#2c3b32;padding:6px 2px;position:relative}
.nav a:hover{color:var(--green)}
.nav a.on{color:var(--green)}
.nav a.on:after{content:"";position:absolute;bottom:-2px;inset-inline-start:0;inset-inline-end:0;height:3px;border-radius:3px;background:var(--yellow)}
.hdr-cta{display:none;align-items:center;gap:7px;background:var(--green);color:#fff;font-weight:700;font-size:14px;
  padding:11px 18px;border-radius:999px;margin-inline-start:14px;box-shadow:0 6px 16px rgba(18,115,63,.28)}
.hdr-cta svg{width:17px;height:17px;fill:#fff}
.mbtn{display:inline-flex;align-items:center;justify-content:center;gap:6px;margin-inline-start:auto;
  border:1.5px solid var(--line);background:#fff;color:var(--green-d);border-radius:12px;padding:9px 12px;font-size:13px;font-weight:700}
.mbtn svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round}
.mmenu{display:none;background:#fff;border-top:1px solid var(--line);max-height:calc(100vh - 64px);overflow:auto}
.mmenu.open{display:block}
.mmenu .mhead{font-size:12px;font-weight:700;color:var(--muted);padding:12px 18px 6px}
.mmenu a{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:13px 18px;font-size:15px;
  border-bottom:1px solid #f1f6f2;font-weight:600}
.mmenu a small{color:var(--muted);font-weight:500;font-size:12px}
.mmenu .mtop{border-bottom:none;border-top:1px solid var(--line)}
@media(min-width:900px){
  .nav{display:flex}.hdr-cta{display:inline-flex}.mbtn{display:none}.mmenu{display:none !important}
  .hdr-in{height:74px}
}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;background:var(--green-d);isolation:isolate}
.hero-bg{position:absolute;inset:0;z-index:-2;width:100%;height:100%;object-fit:cover;object-position:38% 45%}
.hero:before{content:"";position:absolute;inset:0;z-index:-1;
  background:linear-gradient(to left,rgba(8,63,35,.95) 0%,rgba(8,63,35,.9) 34%,rgba(8,63,35,.62) 62%,rgba(8,63,35,.22) 100%)}
.hero-in{position:relative;padding:40px 16px 44px;min-height:450px;display:flex;align-items:center}
.hero-copy{max-width:520px;color:#fff}
.hero h1{margin:0 0 12px;font-size:27px;line-height:1.42;font-weight:800;letter-spacing:-.2px;text-shadow:0 2px 14px rgba(0,0,0,.25)}
.hero h1 .u{position:relative;display:inline-block;white-space:nowrap}
.hero h1 .u:after{content:"";position:absolute;inset-inline-start:0;inset-inline-end:0;bottom:-4px;height:8px;border-radius:6px;
  background:var(--yellow);opacity:.95;z-index:-1}
.hero p{margin:0 0 22px;font-size:14.5px;line-height:1.85;color:#f2faf4;max-width:430px;text-shadow:0 1px 10px rgba(0,0,0,.55)}
.hero-btns{display:flex;flex-wrap:wrap;gap:10px}
.btn-wa{display:inline-flex;align-items:center;gap:8px;background:var(--green);color:#fff;font-weight:800;font-size:14.5px;
  padding:13px 22px;border-radius:999px;box-shadow:0 8px 22px rgba(0,0,0,.22);border:1.5px solid rgba(255,255,255,.14)}
.btn-wa svg{width:18px;height:18px;fill:#fff}
.hero-btns .btn-wa{position:relative;isolation:isolate;animation:ctabeat 2.8s ease-in-out infinite}
.hero-btns .btn-wa:after{content:"";position:absolute;inset:0;border-radius:999px;background:var(--green);
  opacity:.34;z-index:-1;animation:ctaring 2.8s ease-out infinite;pointer-events:none}
@keyframes ctabeat{0%,100%{transform:scale(1);box-shadow:0 8px 22px rgba(0,0,0,.22)}
  50%{transform:scale(1.02);box-shadow:0 12px 28px rgba(0,0,0,.3)}}
@keyframes ctaring{0%{transform:scale(1);opacity:.3}72%{transform:scale(1.24);opacity:0}100%{transform:scale(1.24);opacity:0}}
.btn-ghost{display:inline-flex;align-items:center;gap:8px;background:#fff;color:var(--green-d);font-weight:800;font-size:14.5px;
  padding:13px 22px;border-radius:999px;box-shadow:0 8px 22px rgba(0,0,0,.16)}
.btn-ghost svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
@media(min-width:900px){
  .hero-in{min-height:520px;padding:56px 0}
  .hero h1{font-size:44px;line-height:1.32}
  .hero p{font-size:17px;max-width:520px}
  .hero-bg{object-position:50% 42%}
}

/* ---------- icon strip ---------- */
.strip{background:#fff;border-bottom:1px solid var(--line)}
.strip-in{display:grid;grid-template-columns:repeat(3,1fr);gap:0}
.strip .it{display:flex;flex-direction:column;align-items:center;gap:5px;padding:12px 5px;border-inline-start:1px solid var(--line);text-align:center}

.strip .ic{width:32px;height:32px;border-radius:50%;background:var(--green-l);display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.strip .ic svg{width:18px;height:18px;fill:var(--green)}
.strip b{font-size:11px;font-weight:700;color:#233a2b;line-height:1.35}
@media(min-width:768px){
  .strip-in{grid-template-columns:repeat(3,1fr);gap:0}
  .strip .it{flex-direction:row;gap:10px;padding:16px 10px;text-align:start}
  .strip .it:first-child{border-inline-start:none}
  .strip .ic{width:38px;height:38px}
  .strip b{font-size:15px}
}

/* ---------- section heading ---------- */
.sec{padding:34px 0 6px}
.sec-h{text-align:center;margin:0 0 20px}
.sec-h h2{margin:0;font-size:22px;font-weight:800;color:#122a1c;display:inline-block;position:relative}
.sec-h h2:after{content:"";position:absolute;inset-inline-start:8%;inset-inline-end:8%;bottom:-7px;height:6px;border-radius:6px;background:var(--yellow)}
.sec-h p{margin:14px 0 0;font-size:13.5px;color:var(--muted)}
@media(min-width:900px){.sec{padding:52px 0 10px}.sec-h h2{font-size:30px}.sec-h p{font-size:15px}}

/* ---------- categories slider ---------- */
.catwrap{position:relative;margin:0 -16px;padding:0}
.cattrack{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;
  padding:2px 16px 10px;scroll-padding-inline:16px;-ms-overflow-style:none;scrollbar-width:none}
.cattrack::-webkit-scrollbar{display:none}
.catcard{flex:0 0 72%;scroll-snap-align:start;position:relative;border-radius:18px;overflow:hidden;
  box-shadow:var(--shadow);background:#eef4ee;aspect-ratio:4/3}
.catcard img{width:100%;height:100%;object-fit:cover;transition:transform .5s ease}
.catcard:active img{transform:scale(1.02)}
.catbar{position:absolute;inset-inline:10px;bottom:10px;background:var(--green);color:#fff;border-radius:999px;
  display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 8px 7px 12px;box-shadow:0 6px 16px rgba(0,0,0,.22)}
.catbar b{font-size:13px;font-weight:700;line-height:1.3}
.catbar .arw{width:28px;height:28px;border-radius:50%;background:#fff;color:var(--green);display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.catbar .arw svg{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.dots{display:flex;justify-content:center;gap:6px;margin-top:2px}
.dots i{width:6px;height:6px;border-radius:50%;background:#cfdccf;transition:.25s}
.dots i.on{background:var(--green);width:18px;border-radius:4px}
@media(min-width:768px){
  .catwrap{margin:0}
  .cattrack{display:grid;padding:0;grid-template-columns:repeat(4,1fr);overflow:visible;gap:16px}
  .catcard{aspect-ratio:3/3.1}
  .dots{display:none}
}

/* ---------- product cards ---------- */
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
@media(min-width:768px){.grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}}
@media(min-width:1100px){.grid{grid-template-columns:repeat(5,minmax(0,1fr))}}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column;
  box-shadow:0 3px 12px rgba(18,75,45,.05);position:relative}
.thumb{position:relative;background:#f4f8f4;aspect-ratio:1/1;display:flex;align-items:center;justify-content:center;padding:8px}
.thumb img{width:100%;height:100%;object-fit:contain}
.oosbadge{position:absolute;top:7px;inset-inline-start:7px;background:#e0392f;color:#fff;font-size:10px;font-weight:700;
  padding:3px 8px;border-radius:999px;z-index:2;box-shadow:0 2px 8px rgba(0,0,0,.18)}
.card .body{padding:9px 9px 10px;display:flex;flex-direction:column;gap:7px;flex:1}
.card .name{margin:0;font-size:12.5px;line-height:1.5;font-weight:700;color:#1b2f22;
  word-break:normal;overflow-wrap:break-word;hyphens:none;
  flex:1 1 auto;min-height:calc(3 * 1.5em)}
.card .price{margin:0;font-size:14px;font-weight:800;color:var(--green-d);display:flex;align-items:baseline;gap:4px}
.card .price .cur{font-size:11px;font-weight:600;color:var(--muted)}
.card .price.none{font-size:11.5px;font-weight:700;color:#a2451d}
.card .order{margin-top:auto;display:flex;align-items:center;justify-content:center;gap:5px;background:var(--green);color:#fff;
  font-weight:700;font-size:12px;padding:9px 6px;border-radius:11px;border:none}
.card .order svg{width:14px;height:14px;fill:#fff;flex:0 0 auto}
.card .order.ask{background:#fff;color:var(--green-d);border:1.5px solid var(--green);box-shadow:none}
.card .order.ask svg{fill:var(--green)}
@media(min-width:768px){
  .card .name{font-size:14px}
  .card .price{font-size:16px}
  .card .order{font-size:13.5px;padding:11px 8px}
  .card .body{padding:12px}
}

/* ---------- bestsellers ---------- */
.best{background:var(--green-l2)}
.best .card{border-color:#dbe8de}

/* ---------- steps ---------- */
.steps{margin:6px 0 0}
.steps-in{background:var(--green-l);border-radius:16px;padding:12px 10px;display:grid;grid-template-columns:1fr;gap:4px}
.step{display:flex;align-items:center;gap:9px;justify-content:flex-start;padding:6px 4px}
.step .n{width:24px;height:24px;border-radius:50%;background:var(--green);color:#fff;font-size:12.5px;font-weight:800;
  display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.step b{font-size:13.5px;font-weight:700;color:#17331f}
.step .ic{width:22px;height:22px;flex:0 0 auto}
.step .ic svg{width:22px;height:22px;fill:var(--green)}
.steps .sep{display:none}
@media(min-width:768px){
  .steps-in{grid-template-columns:1fr auto 1fr auto 1fr;align-items:center;padding:16px 22px}
  .steps .sep{display:flex;align-items:center;justify-content:center;color:var(--green);opacity:.6}
  .steps .sep svg{width:34px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}
  .step b{font-size:15px}
}

/* ---------- green band ---------- */
.band{margin:34px 0 8px}
.band-in{position:relative;overflow:hidden;border-radius:22px;background:linear-gradient(120deg,var(--green-x),var(--green) 70%);
  color:#fff;padding:26px 18px;display:flex;flex-direction:column;gap:14px}
.band-in:after{content:"";position:absolute;inset-inline-end:-40px;top:-40px;width:180px;height:180px;border-radius:50%;
  background:rgba(255,198,26,.14)}
.band h3{margin:0;font-size:21px;line-height:1.5;font-weight:800;position:relative}
.band h3 .u{position:relative;display:inline-block;white-space:nowrap}
.band h3 .u:after{content:"";position:absolute;inset-inline-start:0;inset-inline-end:0;bottom:-3px;height:6px;border-radius:6px;background:var(--yellow)}
.band p{margin:0;font-size:13.5px;color:#dff0e3;position:relative}
.band .btn-y{display:inline-flex;align-items:center;gap:8px;align-self:flex-start;background:var(--yellow);color:#2a2300;
  font-weight:800;font-size:14.5px;padding:13px 22px;border-radius:999px;position:relative;box-shadow:0 8px 20px rgba(0,0,0,.22)}
.band .btn-y svg{width:18px;height:18px;fill:var(--green-d)}
@media(min-width:900px){
  .band-in{padding:38px 40px;flex-direction:row;align-items:center;justify-content:space-between;gap:26px}
  .band h3{font-size:30px}
  .band p{font-size:15px;max-width:430px}
  .band .btn-y{font-size:16px;padding:15px 26px}
}

/* ---------- category groups ---------- */
.pgrid{row-gap:10px;align-items:start}
.cathead{grid-column:1/-1;display:flex;align-items:center;gap:10px;margin:22px 0 6px;
  padding:11px 14px;border-radius:14px;background:linear-gradient(135deg,var(--green) 0%,var(--green-d) 100%);
  color:#fff;font-size:16px;font-weight:800;letter-spacing:.2px;scroll-margin-top:78px;
  box-shadow:0 6px 18px rgba(11,87,48,.16)}
.cathead:first-child{margin-top:0}
.cathead:before{content:"";width:5px;height:20px;border-radius:3px;background:var(--yellow);flex:0 0 auto;
  transform-origin:50% 100%}
.cathead.reveal{opacity:0;transform:translateY(14px)}
.cathead.reveal:before{transform:scaleY(.15)}
.cathead.reveal.in{opacity:1;transform:none;transition:opacity .4s ease,transform .45s cubic-bezier(.2,.7,.3,1)}
.cathead.reveal.in:before{transform:none;transition:transform .45s cubic-bezier(.2,.7,.3,1) .08s}
@media(min-width:900px){.cathead{font-size:20px;margin:32px 0 10px;padding:13px 18px}
  .cathead:before{width:6px;height:24px}}
.catgroup{margin-top:26px;scroll-margin-top:78px}
.catgroup h3{margin:0 0 10px;font-size:17px;font-weight:800;color:#122a1c;display:flex;align-items:center;gap:8px}
.catgroup h3 span{font-size:11.5px;font-weight:700;color:var(--green);background:var(--green-l);border-radius:999px;padding:2px 9px}
.catgroup h3:before{content:"";width:6px;height:22px;border-radius:4px;background:var(--yellow);display:inline-block}
@media(min-width:900px){.catgroup h3{font-size:21px;margin-bottom:14px}}

/* ---------- faq ---------- */
.faq{background:var(--green-l2);margin-top:34px;padding:32px 0 34px}
.faq details{background:#fff;border:1px solid #dfeae1;border-radius:14px;margin-bottom:9px;padding:0 14px}
.faq summary{list-style:none;cursor:pointer;font-weight:700;font-size:14px;padding:14px 0;display:flex;align-items:center;gap:10px}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"+";margin-inline-start:auto;font-size:20px;color:var(--green);font-weight:700;line-height:1}
.faq details[open] summary:after{content:"−"}
.faq details p{margin:0 0 14px;font-size:13.5px;color:#41544a;line-height:1.9}
@media(min-width:900px){.faq summary{font-size:15.5px}.faq details p{font-size:14.5px}}

/* ---------- footer ---------- */
footer{background:linear-gradient(180deg,#0a4527 0%,#062e19 100%);color:#a9c9b3;padding:34px 0 0;text-align:start}
.fcols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 18px}
.fbrand{grid-column:1 / -1;display:flex;gap:12px;align-items:flex-start;text-align:start}
.fbrand img{width:50px;height:50px;border-radius:14px;object-fit:cover;flex:0 0 auto}
.fbrand b{display:block;color:#fff;font-size:19px;font-weight:800;line-height:1.3;letter-spacing:.2px}
.fbrand p{margin:8px 0 0;font-size:12.5px;line-height:1.9;color:#9dbfa9}
footer h4{margin:0 0 12px;font-size:15px;font-weight:800;color:#fff;letter-spacing:.2px}
footer ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
footer a,footer li{font-size:12.5px;line-height:1.6;color:#9dbfa9}
footer a{transition:color .2s}
footer a:hover{color:#fff}
.fcontact a{display:flex;align-items:center;gap:8px;color:#d8ecde;font-weight:700;font-size:13px}
.fcontact svg{width:16px;height:16px;fill:var(--yellow);flex:0 0 auto}
.fcontact li.plain{color:#8fb59c}
.fbar{grid-column:1 / -1;margin-top:14px;padding:16px 14px 22px;font-size:11px;line-height:1.8;color:#7ba98c;text-align:center}
@media(min-width:900px){
  .fcols{grid-template-columns:1.5fr 1fr 1fr 1.3fr;gap:34px}
  .fbrand{grid-column:auto}
  .fbrand b{font-size:20px}
  footer h4{font-size:16px}
  footer a,footer li{font-size:13.5px}
  .fbar{text-align:start;padding-inline:0;margin-top:18px}
}

/* ---------- floating wa ---------- */
.fab{position:fixed;bottom:18px;inset-inline-end:16px;z-index:70;width:56px;height:56px;border-radius:50%;background:var(--wa);
  display:flex;align-items:center;justify-content:center;box-shadow:0 10px 26px rgba(37,211,102,.45);
  animation:fabbeat 2.6s ease-in-out infinite;will-change:transform}
.fab svg{width:30px;height:30px;fill:#fff}
.fab:before,.fab:after{content:"";position:absolute;inset:0;border-radius:50%;background:var(--wa);opacity:.5;z-index:-1;
  pointer-events:none;animation:fabring 2.6s ease-out infinite}
.fab:after{animation-delay:1.3s}
@keyframes fabbeat{0%,100%{transform:scale(1)}45%{transform:scale(1.07)}60%{transform:scale(1)}}
@keyframes fabring{0%{transform:scale(1);opacity:.45}75%{transform:scale(2.05);opacity:0}100%{transform:scale(2.05);opacity:0}}
@media(prefers-reduced-motion:reduce){.cathead.reveal,.cathead.reveal:before{opacity:1;transform:none;transition:none}
.fab,.fab:before,.fab:after{animation:none}
.hero-btns .btn-wa,.hero-btns .btn-wa:after{animation:none}}
@media(min-width:900px){.fab{width:62px;height:62px;bottom:24px}}
"""

JS = r"""
/* ===== رقم الواتساب: من هنا فقط ===== */
var WA_NUMBER = "201009891335";
(function(){
  var built = "201009891335";
  if (WA_NUMBER !== built){
    document.querySelectorAll('a[href*="wa.me/"]').forEach(function(a){
      a.href = a.href.replace("wa.me/"+built, "wa.me/"+WA_NUMBER);
    });
    document.querySelectorAll('a[href^="tel:"]').forEach(function(a){ a.href = "tel:+"+WA_NUMBER; });
    document.querySelectorAll("[data-wa-num]").forEach(function(el){
      el.textContent = WA_NUMBER.replace(/^966/,"0").replace(/^20/,"0");
    });
  }
})();

/* ===== قائمة الفون ===== */
(function(){
  var btn = document.getElementById('mbtn');
  var menu = document.getElementById('mmenu');
  if(!btn || !menu) return;
  btn.addEventListener('click', function(){
    var open = menu.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  menu.addEventListener('click', function(e){
    if (e.target.closest('a')) { menu.classList.remove('open'); btn.setAttribute('aria-expanded','false'); }
  });
})();

/* ===== سلايدر الأقسام: يقف على كل كارت شويه وبعدين ينقله لوحده ===== */
(function(){
  var track = document.getElementById('cattrack');
  if(!track) return;
  var cards = [].slice.call(track.children);
  var dots  = [].slice.call(document.querySelectorAll('#catdots i'));
  var mq    = window.matchMedia('(min-width: 768px)');
  var idx = 0, timer = null, paused = false, resumeT = null, visible = true;
  var TICK = 3400;              /* كل قد ايه ينقل */
  var IDLE = 4500;              /* بعد ما يسيبها بإيده، يرجع يمشي لوحده */

  function paint(){
    if(!dots.length) return;
    dots.forEach(function(d,i){ d.className = (i===idx ? 'on' : ''); });
  }
  function go(i){
    if (mq.matches) return;
    idx = (i + cards.length) % cards.length;
    cards[idx].scrollIntoView({behavior:'smooth', inline:'start', block:'nearest'});
    paint();
  }
  function step(){ if (paused || !visible || mq.matches) return; go(idx + 1); }
  function start(){ stop(); if (mq.matches || !visible) return; timer = setInterval(step, TICK); }
  function stop(){ if (timer){ clearInterval(timer); timer = null; } }
  function pause(){ paused = true; stop(); if (resumeT){ clearTimeout(resumeT); resumeT = null; } }
  function resumeSoon(){
    if (resumeT) clearTimeout(resumeT);
    resumeT = setTimeout(function(){ paused = false; start(); }, IDLE);
  }

  ['pointerdown','touchstart','mousedown','wheel'].forEach(function(ev){
    track.addEventListener(ev, pause, {passive:true});
  });
  ['pointerup','touchend','touchcancel','mouseup','pointercancel'].forEach(function(ev){
    track.addEventListener(ev, resumeSoon, {passive:true});
  });
  track.addEventListener('mouseleave', function(){ if(!mq.matches) resumeSoon(); });

  if (window.IntersectionObserver){
    new IntersectionObserver(function(es){
      visible = es[0].isIntersecting;
      if (visible && !paused) start(); else stop();
    }, {threshold:0.25}).observe(track);
  }
  document.addEventListener('visibilitychange', function(){ document.hidden ? stop() : start(); });
  if (mq.addEventListener){
    mq.addEventListener('change', function(){ if(mq.matches) stop(); else start(); });
  }
  paint();
  start();
})();

/* reveal category bands once, as they enter the viewport */
(function(){
  var heads = document.querySelectorAll('.cathead');
  if(!heads.length) return;
  if(!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(en){
      if(en.isIntersecting){ en.target.classList.add('in'); io.unobserve(en.target); }
    });
  }, {threshold:0.12, rootMargin:'0px 0px -6% 0px'});
  heads.forEach(function(el){ el.classList.add('reveal'); io.observe(el); });
})();
"""


def get(url, binary=False, tries=6):
    """Polite fetch: the store rate-limits bursts, so back off and retry."""
    last = None
    for attempt in range(tries):
        try:
            time.sleep(0.4)
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            last = e
            code = getattr(e, "code", None)
            if code in (429, 503, 502, 504) or code is None:
                time.sleep(6 * (attempt + 1))
                continue
            raise
    raise last


def product_urls():
    idx = get(BASE + "/sitemap.xml")
    out = []
    for sm in re.findall(r"<loc>([^<]+)</loc>", idx):
        if "/sitemap-" not in sm:
            continue
        xml = get(sm)
        out += [u for u in re.findall(r"<loc>([^<]+)</loc>", xml) if re.search(r"/p\d+$", u)]
    return out


def parse_page(url):
    html = get(urllib.parse.quote(url, safe=":/"))
    sku = re.search(r"/p(\d+)$", url)
    sku = sku.group(1) if sku else ""
    name = None
    price = None
    in_stock = None
    image = None
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except Exception:  # noqa: BLE001
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else []
        for node in nodes:
            if not isinstance(node, dict) or node.get("@type") != "Product":
                continue
            name = name or node.get("name")
            img = node.get("image")
            if isinstance(img, list):
                img = img[0] if img else None
            image = image or img
            offers = node.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if isinstance(offers, dict):
                price = price or offers.get("price")
                av = str(offers.get("availability") or "")
                if av:
                    in_stock = "InStock" in av and "OutOfStock" not in av
    cat = re.search(r'property="product:category"\s+content="([^"]*)"', html)
    raw_cat = cat.group(1).strip() if cat else ""
    skip = {"تسوق الكل", "منتجات أقل سعرا", "عروض", "الكل", "تخفيضات", "وصل حديثاً"}
    parts = [p.strip() for p in raw_cat.split(",") if p.strip() and p.strip() not in skip]
    cat = parts[0] if parts else None
    if not name:
        m = re.search(r'<meta property="og:title" content="([^"]*)"', html)
        name = m.group(1).strip() if m else None
    if in_stock is None:
        m = re.search(r'"quantity"\s*:\s*(\d+)', html)
        if m:
            in_stock = int(m.group(1)) > 0
    if image is None:
        m = re.search(r'<meta property="og:image" content="([^"]*)"', html)
        image = m.group(1) if m else None
    return {"sku": sku, "name": name or "", "cat": cat or "منتجات أخرى",
            "price": price, "in_stock": bool(in_stock), "image": image, "url": url}


def image_for(item):
    """Reuse the image already in the site folder, else download it."""
    os.makedirs(IMG_DIR, exist_ok=True)
    for ext in (".jpg", ".png", ".webp", ".jpeg"):
        p = os.path.join(IMG_DIR, "p%s%s" % (item["sku"], ext))
        if os.path.exists(p) and os.path.getsize(p) > 2000:
            return "assets/img/p%s%s" % (item["sku"], ext)
    if not item["image"]:
        return ""
    ext = os.path.splitext(urllib.parse.urlparse(item["image"]).path)[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    path = os.path.join(IMG_DIR, "p%s%s" % (item["sku"], ext))
    try:
        data = get(item["image"], binary=True)
        if len(data) < 2000:
            return ""
        with open(path, "wb") as f:
            f.write(data)
        return "assets/img/p%s%s" % (item["sku"], ext)
    except Exception as e:  # noqa: BLE001
        print("image failed", item["sku"], e)
        return ""



def _load_map(name):
    p = os.path.join(HERE, name)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return {}
    return {}


CAT_BY_SKU = _load_map("category-map.json")
CAT_BY_NAME = _load_map("category-map-names.json")


def norm_name(s):
    s = re.sub(r"[\u064B-\u0652]", "", s or "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


BEST_NAMES = [
    "المرجيحة الجدارية المعلقة",
    "لعبة جذابة كوخ ازرق مع زحليقتين مع مرجيحتين احدهما كرسي عائلي رائع",
    "لعبة جماعية برج مع 2 زحليقة مع مرجيحة كرسي للعائله",
    "ميزان شخصين",
    "لعبة جماعية كبيرة الحجم",
    "لعبة جماعية للاطفال مكونة من 2قبة واشكال ديكورية وسلم للصعود وعدد 2 مراجيح وزحليقة مفردة واخرى مزدوجة وزحليقة حلزونية",
    "لعبة جماعية برج مع 3 زحليقة مع 2 مرجيحة",
    "لعبة جماعية مكونة من قبة ديكورية وعدد 3 زحاليق متنوعة وعدد 3 مراجيح مزودة باشكال ديكورية"
]

def order_like_before(items):
    """Keep the page order stable: existing skus keep their place, new ones go last."""
    prev = []
    if os.path.exists(PRODUCTS):
        try:
            prev = [p.get("sku") for p in json.load(open(PRODUCTS, encoding="utf-8"))]
        except Exception:
            prev = []
    rank = {s: i for i, s in enumerate(prev)}
    items.sort(key=lambda p: (rank.get(p["sku"], 10 ** 6), p["cat"], p["name"]))
    best_ids = []
    if os.path.exists(BEST_FILE):
        best_ids = json.load(open(BEST_FILE)).get("ids", [])
    if best_ids:
        known = {p["sku"] for p in items}
        head = [p for s in best_ids for p in items if p["sku"] == s and s in known]
        rest = [p for p in items if p["sku"] not in set(best_ids)]
        items = head + rest
    else:
        want = {norm_name(n): i for i, n in enumerate(BEST_NAMES)}
        seen = set()
        head = []
        for p in sorted([p for p in items if norm_name(p["name"]) in want],
                        key=lambda p: want[norm_name(p["name"])]):
            k = norm_name(p["name"])
            if k in seen:
                continue
            seen.add(k)
            head.append(p)
        if len(head) >= 6:
            picked = {p["sku"] for p in head[:8]}
            items = head[:8] + [p for p in items if p["sku"] not in picked]
    return items


def scrape_products():
    urls = product_urls()
    print("product urls:", len(urls))
    cap = int(os.environ.get("LIMIT", "0"))
    if cap:
        urls = urls[:cap]
    items = []
    skipped = 0
    for u in urls:
        try:
            r = parse_page(u)
            if r and r["name"]:
                items.append(r)
            else:
                skipped += 1
        except Exception as e:  # noqa: BLE001
            skipped += 1
            print("skip", u[-40:], repr(e)[:120])
        if skipped > len(urls) // 8:
            sys.exit("ABORT: %d of %d pages failed, store looks rate-limited" % (skipped, len(urls)))
    print("parsed:", len(items), "skipped:", skipped)
    out = []
    for it in items:
        price = it["price"]
        price_s = ""
        if price not in (None, "", 0):
            try:
                price_s = "{:,}".format(int(float(price))) + " ر.س"
            except Exception:
                price_s = str(price) + " ر.س"
        cat = CAT_BY_SKU.get(it["sku"]) or CAT_BY_NAME.get(norm_name(it["name"])) or it["cat"]
        out.append({"sku": it["sku"], "cat": cat, "name": it["name"],
                    "price": price_s, "oos": not it["in_stock"], "img": image_for(it)})
    out = order_like_before(out)
    oos = sum(1 for x in out if x["oos"])
    noprice = sum(1 for x in out if not x["price"])
    noimg = sum(1 for x in out if not x["img"])
    print("items:", len(out), "oos:", oos, "no price:", noprice, "no image:", noimg)
    if not os.environ.get("LIMIT") and len(out) < MIN_PRODUCTS:
        sys.exit("ABORT: only %d products (floor %d)" % (len(out), MIN_PRODUCTS))
    if noimg > 5 and not os.environ.get("LIMIT"):
        sys.exit("ABORT: %d products without an image" % noimg)
    return out


def wa(msg):
    return "https://wa.me/%s?text=%s" % (WA, urllib.parse.quote(msg, safe=""))

def digits(s):
    return re.sub(r"\D", "", s or "")

MSG_QUOTE = "السلام عليكم، أبغى عرض سعر لألعاب الحدائق من صفحة الحدائق الترفيهية"
MSG_HERO  = "السلام عليكم، أبغى أعرف أسعار ألعاب الحدائق من صفحة الحدائق الترفيهية"

def parse_price(p):
    if not p: return None, None
    num = re.sub(r"[^\d,]", "", p).strip()
    return (num or None), p

def card_html(p, wa_msg):
    num, raw = parse_price(p["price"])
    oos = p["oos"]
    if oos and not num:
        price = '<p class="price none">السعر غير معلن</p>'
    elif num:
        price = '<p class="price">%s <span class="cur">ر.س</span></p>' % num
    else:
        price = '<p class="price none">السعر غير معلن</p>'
    badge = '<span class="oosbadge">غير متوفر</span>' if oos else ""
    label = "اسأل عن التوفر" if oos else "اطلب الآن"
    cls = "order ask" if oos else "order"
    return (
      '<article class="card">'
      '<div class="thumb">%s<img src="%s" alt="%s" loading="lazy" width="500" height="500"></div>'
      '<div class="body"><h3 class="name">%s</h3>%s'
      '<a class="%s" href="%s" target="_blank" rel="noopener">%s%s</a>'
      '</div></article>'
    ) % (badge, p["img"], p["name"], p["name"], price, cls, wa(wa_msg), WA_ICON_SM, label)

WA_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18a8 8 0 0 1-4.1-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8 8 0 1 1 12 20Zm4.5-5.9c-.2-.1-1.4-.7-1.6-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.5 6.5 0 0 1-1.9-1.2 7.2 7.2 0 0 1-1.3-1.7c-.1-.2 0-.4.1-.5l.4-.5.3-.5v-.5l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 2.9 2.9 0 0 0-.9 2.1 5 5 0 0 0 1.1 2.7 11 11 0 0 0 4.2 3.7 9 9 0 0 0 1.4.5 3.4 3.4 0 0 0 1.6.1 2.6 2.6 0 0 0 1.7-1.2 2.1 2.1 0 0 0 .2-1.2c-.1-.1-.3-.2-.5-.3Z"/></svg>')
WA_ICON_SM = WA_ICON
ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 6l-6 6 6 6"/></svg>'

products = products = scrape_products()
json.dump(products, open(PRODUCTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
best = products[:8]
grid = products[8:]

# ---- categories, in order of first appearance
cats = []
for p in grid:
    if p["cat"] not in cats: cats.append(p["cat"])
counts = {c: sum(1 for p in grid if p["cat"] == c) for c in cats}
groups = {c: [p for p in grid if p["cat"] == c] for c in cats}

from PIL import Image as _Im

def _aspect(path):
    try:
        with _Im.open(os.path.join(SRC, path)) as im:
            return im.size[0] / im.size[1]
    except Exception:
        return 1.0

def cat_image(cat):
    items = groups[cat]
    wide = [p for p in items if _aspect(p["img"]) >= 1.2]
    return (wide or items)[0]["img"]

CAT_CARDS = [(c, cat_image(c)) for c in cats]

def anchor(cat):
    return "cat-" + str(cats.index(cat) + 1)

# ---------- header ----------
nav = [("#top", "الرئيسية"), ("#cats", "الأقسام"), ("#best", "الأكثر مبيعاً"),
       ("#products", "المنتجات"), ("#faq", "الأسئلة الشائعة"), ("#contact", "تواصل معنا")]
nav_html = "".join('<a href="%s">%s</a>' % (h, t) for h, t in nav)

menu_items = "".join(
    '<a href="#%s"><span>%s</span></a>' % (anchor(c), c) for c in cats
)

# ---------- category cards ----------
cat_cards = "".join(
    '<a class="catcard" href="#%s"><img src="%s" alt="%s" loading="lazy">'
    '<span class="catbar"><b>%s</b><span class="arw">%s</span></span></a>'
    % (anchor(c), img, c, c, ARROW) for c, img in CAT_CARDS
)
dots = "".join('<i class="%s"></i>' % ("on" if i == 0 else "") for i in range(len(CAT_CARDS)))

# ---------- bestsellers ----------
best_html = ""
for p in best:
    m = ("السلام عليكم، أبغى أطلب %s بسعر %s ريال من صفحة الحدائق الترفيهية"
         % (p["name"], parse_price(p["price"])[0] or ""))
    best_html += card_html(p, m)

# ---------- product groups ----------
groups_html = '<div class="grid pgrid">'
for i, c in enumerate(cats):
    cards = "".join(
        card_html(p, ("السلام عليكم، أبغى أطلب %s بسعر %s ريال من صفحة الحدائق الترفيهية"
                      % (p["name"], parse_price(p["price"])[0] or ""))
                  if not p["oos"] else
                  "السلام عليكم، أبغى أسأل عن توفر %s من صفحة الحدائق الترفيهية" % p["name"])
        for p in groups[c])
    groups_html += '<h3 class="cathead" id="%s">%s</h3>%s' % (anchor(c), c, cards)
groups_html += '</div>'

# ---------- faq ----------
faq = [
 ("هل هناك خدمه تركيب للالعاب عند التوصيل؟",
  "نعم ، بكل تأكيد لدينا موظفين متخصصين في تركيب الالعاب سوا في الحدائق العامه و كذلك الحدائق المنزليه"),
 ("هل هناك استرجاع للالعاب ؟",
  "يمكن الاسترجاع قبل التركيب في حال ما اعجبت العميل ولكن بعد التركيب لايمكن الاسترجاع"),
 ("متى يتم شحن المنتج أو اللعبه داخل وخارج الرياض؟",
  "يتم شحن اللعبه بنفس اليوم داخل الرياض ، أما خارج الرياض يكون من 2 إلى 4 ايام لشحن المنتج."),
 ("ماهي طرق الدفع في متجركم؟",
  "كل طرق الدفع متوفره في المتجر منها تابي و تمارا و ايضا التحويل البنكي ."),
 ("هل يمكن إلغاء الطلب؟",
  "نعم، يمكنك إلغاء الطلب قبل شحنه بالاتصال بفريق خدمة العملاء وطلب الإلغاء. ومع ذلك، يرجى ملاحظة أنه قد تنطبق رسوم إلغاء على الطلبات التي تمت الموافقة عليها وتم تجهيزها بالفعل."),
 ("هل هناك ضمان على المنتجات الموجودة في المتجر؟",
  "نعم، نحن نقدم ضمانًا على جميع المنتجات الموجودة في متجرنا. يرجى الرجوع إلى صفحة \"سياسة الضمان\" لمزيد من التفاصيل."),
 ("هل يمكنني تغيير عنوان الشحن بعد تأكيد الطلب؟",
  "نعم، يمكنك تغيير عنوان الشحن باتباع الخطوات الموجودة في صفحة \"تعديل الطلب\" في حسابك قبل أن يتم شحن الطلب."),
]
faq_html = "".join("<details><summary>%s</summary><p>%s</p></details>" % (q, a) for q, a in faq)

foot_cats = "".join('<li><a href="#%s">%s</a></li>' % (anchor(c), c) for c in cats[:6])

HTML = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>الحدائق الترفيهية | ألعاب حدائق وملاعب — توريد وتركيب</title>
<meta name="description" content="ألعاب حدائق وملاعب خارجية: مراجيح وزحاليق وألعاب جماعية وهزازات وموازين وأرضيات. توريد وتركيب داخل الرياض وخارجها، وطلب مباشر على واتساب.">
<meta property="og:title" content="الحدائق الترفيهية | ألعاب حدائق وملاعب">
<meta property="og:description" content="نصنع مساحات مليانة لعب وابتسامات — تشكيلة ألعاب حدائق بأسعارها وطلب مباشر على واتساب.">
<meta property="og:image" content="assets/hero.jpg">
<meta name="theme-color" content="#12733f">
<link rel="icon" href="assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>__CSS__</style>
</head>
<body>

<header class="hdr">
  <div class="wrap hdr-in">
    <a class="brand" href="#top">
      <img src="assets/logo.jpg" alt="شعار الحدائق الترفيهية" width="42" height="42">
      <span class="bt"><b>الحدائق الترفيهية</b><span>ألعاب حدائق وملاعب — توريد وتركيب</span></span>
    </a>
    <nav class="nav">__NAV__</nav>
    <a class="hdr-cta" href="__WA_QUOTE__" target="_blank" rel="noopener">__WA_ICON__ اطلب عرض سعر</a>
    <button class="mbtn" id="mbtn" aria-expanded="false" aria-controls="mmenu">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg> الأقسام
    </button>
  </div>
  <div class="mmenu" id="mmenu">
    <div class="mhead">أقسام المتجر</div>
    __MENU__
    <a class="mtop" href="#best"><span>الأكثر مبيعاً</span></a>
    <a href="#faq"><span>الأسئلة الشائعة</span></a>
    <a href="__WA_QUOTE__" target="_blank" rel="noopener"><span>اطلب عرض سعر على واتساب</span></a>
  </div>
</header>

<section class="hero" id="top">
  <img class="hero-bg" src="assets/hero.jpg" alt="" aria-hidden="true">
  <div class="wrap hero-in">
    <div class="hero-copy">
      <h1>نصنع مساحات مليانة<br><span class="u">لعب وابتسامات</span></h1>
      <p>توريد وتركيب ألعاب الحدائق والملاعب داخل الرياض وخارجها. اختر اللعبة اللي عجبتك واطلبها على واتساب بسعرها المعلن.</p>
      <div class="hero-btns">
        <a class="btn-wa" href="__WA_HERO__" target="_blank" rel="noopener">__WA_ICON__ اطلب عرض سعر</a>
        <a class="btn-ghost" href="#products"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 6l-6 6 6 6"/></svg> تصفح الألعاب</a>
      </div>
    </div>
  </div>
</section>

<div class="strip"><div class="wrap strip-in">
  <div class="it"><span class="ic"><svg viewBox="0 0 24 24"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7Zm0 9.5A2.5 2.5 0 1 1 12 6a2.5 2.5 0 0 1 0 5.5Z"/></svg></span><b>خدمة داخل الرياض وخارجها</b></div>
  <div class="it"><span class="ic"><svg viewBox="0 0 24 24"><path d="M12 2l8 3v6c0 5-3.4 9.2-8 11-4.6-1.8-8-6-8-11V5l8-3Zm-1 13.4 5-5-1.4-1.4L11 12.6 8.9 10.5 7.5 11.9 11 15.4Z"/></svg></span><b>ضمان على المنتجات</b></div>
  <div class="it"><span class="ic"><svg viewBox="0 0 24 24"><path d="M12 15.5A3.5 3.5 0 1 1 12 8.5a3.5 3.5 0 0 1 0 7Zm7.4-2.6.1-1-.1-1 2-1.5-1.8-3.1-2.3.9a8 8 0 0 0-1.7-1L15.2 3h-3.5l-.4 2.2a8 8 0 0 0-1.7 1l-2.3-.9L5.5 8.4l2 1.5-.1 1 .1 1-2 1.5 1.8 3.1 2.3-.9a8 8 0 0 0 1.7 1l.4 2.2h3.5l.4-2.2a8 8 0 0 0 1.7-1l2.3.9 1.8-3.1-2-1.5Z"/></svg></span><b>توريد وتركيب مع التوصيل</b></div>
</div></div>

<section class="sec" id="cats">
  <div class="wrap">
    <div class="sec-h"><h2>اختار عالم اللعب المناسب</h2></div>
    <div class="catwrap">
      <div class="cattrack" id="cattrack">__CAT_CARDS__</div>
      <div class="dots" id="catdots">__DOTS__</div>
    </div>
  </div>
</section>

<section class="sec best" id="best">
  <div class="wrap">
    <div class="sec-h"><h2>منتجاتنا الأكثر مبيعاً</h2><p>أكثر الألعاب اللي عليها طلب من عملائنا</p></div>
    <div class="grid">__BEST__</div>
    <div class="steps"><div class="steps-in">
      <div class="step"><span class="n">1</span><span class="ic"><svg viewBox="0 0 24 24"><path d="M9 11a4 4 0 1 1 8 0c0 3-4 6-4 6s-4-3-4-6Zm4-1.6A1.6 1.6 0 1 1 13 6a1.6 1.6 0 0 1 0 3.4ZM3 20l5-3 5 3 5-3 3 2v1H3v-1Z"/></svg></span><b>اختار اللعبة</b></div>
      <span class="sep"><svg viewBox="0 0 34 16"><path d="M30 8H6M11 3 6 8l5 5"/></svg></span>
      <div class="step"><span class="n">2</span><span class="ic"><svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Z"/></svg></span><b>اطلب عرض السعر</b></div>
      <span class="sep"><svg viewBox="0 0 34 16"><path d="M30 8H6M11 3 6 8l5 5"/></svg></span>
      <div class="step"><span class="n">3</span><span class="ic"><svg viewBox="0 0 24 24"><path d="M3 7h11v8H3V7Zm11 3h4l3 3v2h-7v-5ZM6.5 19a1.8 1.8 0 1 1 0-3.6 1.8 1.8 0 0 1 0 3.6Zm11 0a1.8 1.8 0 1 1 0-3.6 1.8 1.8 0 0 1 0 3.6Z"/></svg></span><b>ننسّق التوصيل والتركيب</b></div>
    </div></div>
  </div>
</section>

<section class="band">
  <div class="wrap">
    <div class="band-in">
      <div>
        <h3>خلّنا نجهّز <span class="u">حديقتك للفرحة</span></h3>
        <p>قل لنا اللعبة اللي عجبتك، وبنرسل لك السعر مع التوصيل والتركيب.</p>
      </div>
      <a class="btn-y" href="__WA_QUOTE__" target="_blank" rel="noopener">__WA_ICON_G__ اطلب عرض سعر الآن</a>
    </div>
  </div>
</section>

<section class="sec" id="products">
  <div class="wrap">
    <div class="sec-h"><h2>كل المنتجات</h2><p>137 لعبة بأسعارها من المتجر — اضغط على أي لعبة واطلبها على واتساب</p></div>
    __GROUPS__
  </div>
</section>

<section class="faq" id="faq">
  <div class="wrap">
    <div class="sec-h"><h2>الأسئلة الشائعة</h2></div>
    __FAQ__
  </div>
</section>

<footer id="contact">
  <div class="wrap">
    <div class="fcols">
      <div class="fbrand">
        <a class="flogo" href="#top" aria-label="الرجوع إلى أعلى الصفحة">
          <img src="assets/logo.jpg" alt="شعار الحدائق الترفيهية" width="46" height="46">
        </a>
        <div>
          <b>الحدائق الترفيهية</b>
          <p>ألعاب حدائق وملاعب خارجية: مراجيح وزحاليق وألعاب جماعية وهزازات وموازين وسلات نفايات وأرضيات، مع التوصيل والتركيب داخل الرياض وخارجها.</p>
        </div>
      </div>
      <div>
        <h4>روابط مهمة</h4>
        <ul>
          <li><a href="#top">الرئيسية</a></li>
          <li><a href="#best">الأكثر مبيعاً</a></li>
          <li><a href="#products">كل المنتجات</a></li>
          <li><a href="#faq">الأسئلة الشائعة</a></li>
        </ul>
      </div>
      <div>
        <h4>الأقسام</h4>
        <ul>__FOOTCATS__</ul>
      </div>
      <div class="fcontact">
        <h4>تواصل معنا</h4>
        <ul>
          <li><a href="__WA_QUOTE__" target="_blank" rel="noopener">__WA_ICON_G__ واتساب: <span data-wa-num>01009891335</span></a></li>
          <li class="plain">خدمة داخل الرياض وخارجها</li>
          <li class="plain">الدفع عند الاستلام، وتابي وتمارا</li>
        </ul>
      </div>
      <div class="fbar">الصور لمنتجات متجر الحدائق الترفيهية، والأسعار كما هي في المتجر يوم 10 ديسمبر 2026.</div>
    </div>
  </div>
</footer>

<a class="fab" href="__WA_QUOTE__" target="_blank" rel="noopener" aria-label="تواصل معنا على واتساب">__WA_ICON_BIG__</a>

<script>__JS__</script>
</body>
</html>
"""

rep = {
 "__CSS__": CSS, "__JS__": JS, "__NAV__": nav_html, "__MENU__": menu_items,
 "__WA_QUOTE__": wa(MSG_QUOTE), "__WA_HERO__": wa(MSG_HERO),
 "__WA_ICON__": WA_ICON, "__WA_ICON_G__": WA_ICON, "__WA_ICON_BIG__": WA_ICON,
 "__CAT_CARDS__": cat_cards, "__DOTS__": dots, "__BEST__": best_html,
 "__GROUPS__": groups_html, "__FAQ__": faq_html, "__FOOTCATS__": foot_cats,
}
html = HTML
for k, v in rep.items():
    html = html.replace(k, v)

os.makedirs(os.path.join(OUT, "assets", "img"), exist_ok=True)
for _name in ("logo.jpg", "hero.jpg"):
    _dst = os.path.join(OUT, "assets", _name)
    if os.path.exists(_dst):
        continue
    for _cand in (os.path.join(HERE, _name), os.path.join(HERE, "1-" + _name), os.path.join(HERE, "2-" + _name)):
        if os.path.exists(_cand):
            shutil.copy(_cand, _dst)
            break
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
print("built", OUT, len(html), "bytes; cards:", len(best), "+", len(grid))
print("cats:", counts)
