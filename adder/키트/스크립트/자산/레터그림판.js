/* 레터 HTML 화면판의 움직이는 그림 다섯(1.3.1 L1 카드 4). `레터쪽.py` 가 레터 HTML 끝에 싣는다.
   계산하지 않는다. 숫자 글은 모두 장부의 「글」 그대로다(`<script id="레터그림재료">` · 장부 키와 꼴로 찾는다).
   값(장부의 「값」)은 막대 길이 · 점 자리 · 칸 색에만 쓴다. 외부 라이브러리 없음.
   그림: 경로(세 시나리오 · 매출 · 영업이익률 · FCFF · 판가 변동률) · 판가와 지난 사이클 · 토네이도 · 가치 브리지 · 열지도 */
(function () {
  "use strict";
  var 재 = document.getElementById("레터그림재료");
  if (!재) { return; }
  var D = JSON.parse(재.textContent);
  var 그 = D.그림, 값표 = D.값;
  var NS = "http://www.w3.org/2000/svg";
  var 시들 = 그.시나리오;
  var 상태 = { 시: "기준", 경로: "매출", 브리지: "기준" };

  function 찾(k) { if (!k) { return null; } var x = 값표[k[0] + "|" + k[1]]; return x ? { 값: x[0], 글: x[1] } : null; }
  function el(이름, 속, 부모) {
    var e = document.createElementNS(NS, 이름);
    for (var a in 속) { if (Object.prototype.hasOwnProperty.call(속, a)) { e.setAttribute(a, 속[a]); } }
    if (부모) { 부모.appendChild(e); }
    return e;
  }
  function 글(부모, x, y, t, 속) {
    var a = { x: x, y: y, "class": "lg-t" };
    for (var k in (속 || {})) { if (Object.prototype.hasOwnProperty.call(속, k)) { a[k] = 속[k]; } }
    var e = el("text", a, 부모); e.textContent = t; return e;
  }
  function 판(폭, 높) { var s = el("svg", { viewBox: "0 0 " + 폭 + " " + 높, "class": "lg-svg", role: "group" }); return s; }
  function 비우기(e) { while (e.firstChild) { e.removeChild(e.firstChild); } }
  function 끝값(목록) { var 낸 = [Infinity, -Infinity]; 목록.forEach(function (v) { if (v !== null && isFinite(v)) { 낸[0] = Math.min(낸[0], v); 낸[1] = Math.max(낸[1], v); } }); return 낸; }

  /* 풀이 띠: 마우스를 올린 칸의 이름과 장부 글을 띠에 적는다 */
  function 풀이(띠, e, 말) {
    e.setAttribute("data-풀이", 말);
    e.addEventListener("mouseenter", function () { 띠.textContent = 말; 띠.classList.add("on"); });
    e.addEventListener("mouseleave", function () { 띠.classList.remove("on"); });
  }

  function 단추들(곳, 목록, 지금, 바꿈) {
    비우기(곳);
    목록.forEach(function (x) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = x[1]; b.className = "lg-b" + (x[0] === 지금 ? " on" : "");
      b.setAttribute("data-값", x[0]);
      b.addEventListener("click", function () { 바꿈(x[0]); });
      곳.appendChild(b);
    });
  }

  /* (가) 세 시나리오 경로 */
  var 경로이름 = { 매출: "매출", 이익률: "영업이익률", FCFF: "회사에 남는 현금흐름(FCFF)", 판가: "판매단가 변동률" };
  function 경로그리기(곳) {
    var 몸 = 곳.querySelector(".lg-몸"), 띠 = 곳.querySelector(".lg-풀이");
    비우기(몸);
    var 열 = 그.열, n = 열.length;
    var 줄 = 상태.경로 === "판가" ? (그.판가[0] || { 시: {} }).시 : 그.경로[상태.경로];
    var W = 720, H = 300, L = 56, R = 16, T = 28, B = 40;
    var s = 판(W, H); 몸.appendChild(s);
    var 모든 = [];
    시들.forEach(function (시) { (줄[시] || []).forEach(function (k) { var x = 찾(k); 모든.push(x ? x.값 : null); }); });
    var r = 끝값(모든.concat([0])); if (!(r[1] > r[0])) { r = [0, 1]; }
    function X(i) { return L + (W - L - R) * (i + 0.5) / n; }
    function Y(v) { return T + (H - T - B) * (1 - (v - r[0]) / (r[1] - r[0])); }
    el("line", { x1: L, x2: W - R, y1: Y(0), y2: Y(0), "class": "lg-0" }, s);
    열.forEach(function (c, i) { 글(s, X(i), H - B + 18, c.해, { "class": "lg-t lg-해" + (c.실적 ? " lg-실" : ""), "text-anchor": "middle" }); });
    var 막대 = 상태.경로 === "매출" || 상태.경로 === "FCFF";
    시들.forEach(function (시) {
      var 키들 = 줄[시] || [], 이번 = 시 === 상태.시;
      var 점 = [];
      키들.forEach(function (k, i) {
        var x = 찾(k); if (!x) { return; }
        점.push([X(i), Y(x.값), x, i]);
      });
      if (막대 && 이번) {
        점.forEach(function (p) {
          var w = (W - L - R) / n * 0.56, y0 = Y(0);
          var b = el("rect", { x: p[0] - w / 2, y: Math.min(p[1], y0), width: w, height: Math.max(1, Math.abs(y0 - p[1])),
            "class": "lg-bar" + (열[p[3]].실적 ? " lg-실" : "") }, s);
          풀이(띠, b, 열[p[3]].해 + " · " + 시 + " · " + p[2].글);
        });
      } else if (!막대) {
        var d = 점.map(function (p, j) { return (j ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ");
        el("path", { d: d, "class": "lg-line lg-" + 시 + (이번 ? " on" : "") }, s);
        if (이번) {
          점.forEach(function (p) {
            var c = el("circle", { cx: p[0], cy: p[1], r: 4.5, "class": "lg-dot lg-" + 시 }, s);
            풀이(띠, c, 열[p[3]].해 + " · " + 시 + " · " + p[2].글);
          });
        }
      }
      if (이번 && 점.length) {
        var 고른 = [점[0], 점[점.length - 1]];
        var 큰 = 점.reduce(function (a, b) { return b[2].값 > a[2].값 ? b : a; });
        if (고른.indexOf(큰) < 0) { 고른.push(큰); }
        고른.forEach(function (p) { 글(s, p[0], p[1] - 9, p[2].글, { "class": "lg-t lg-값", "text-anchor": "middle" }); });
      }
    });
    곳.querySelector(".lg-설명").textContent = 경로이름[상태.경로] + " · " + 상태.시 + " 시나리오. 옅은 선은 다른 두 시나리오, 회색 해는 실적입니다. 점이나 막대에 마우스를 올리면 그 해의 값이 나옵니다.";
  }

  /* (마) 판가 경로와 지난 사이클 */
  function 판가그리기(곳) {
    var 몸 = 곳.querySelector(".lg-몸"), 띠 = 곳.querySelector(".lg-풀이");
    비우기(몸);
    var 열 = 그.열, n = 열.length, 판가 = (그.판가[0] || { 시: {} }).시[상태.시] || [], 이익 = 그.경로.이익률[상태.시] || [];
    var W = 720, H = 320, L = 56, R = 16, T = 24, B = 40, 가운데 = T + (H - T - B) * 0.55;
    var s = 판(W, H); 몸.appendChild(s);
    var pv = 판가.map(function (k) { var x = 찾(k); return x ? x.값 : null; }), iv = 이익.map(function (k) { var x = 찾(k); return x ? x.값 : null; });
    var rp = 끝값(pv.concat([0])), ri = 끝값(iv.concat([0]));
    function X(i) { return L + (W - L - R) * (i + 0.5) / n; }
    function Yp(v) { var m = Math.max(Math.abs(rp[0]), Math.abs(rp[1])) || 1; return 가운데 - (H - B - 가운데 - 4) * v / m; }
    function Yi(v) { return T + (가운데 - T - 14) * (1 - (v - ri[0]) / ((ri[1] - ri[0]) || 1)); }
    el("line", { x1: L, x2: W - R, y1: 가운데, y2: 가운데, "class": "lg-0" }, s);
    열.forEach(function (c, i) { 글(s, X(i), H - B + 18, c.해, { "class": "lg-t lg-해" + (c.실적 ? " lg-실" : ""), "text-anchor": "middle" }); });
    판가.forEach(function (k, i) {
      var x = 찾(k); if (!x) { return; }
      var w = (W - L - R) / n * 0.5, y = Yp(x.값);
      var b = el("rect", { x: X(i) - w / 2, y: Math.min(y, 가운데), width: w, height: Math.max(1, Math.abs(y - 가운데)), "class": "lg-bar " + (x.값 < 0 ? "lg-내림" : "lg-오름") }, s);
      풀이(띠, b, 열[i].해 + " · 판매단가 변동률 · " + x.글);
      글(s, X(i), x.값 < 0 ? y + 12 : y - 4, x.글, { "class": "lg-t lg-값작", "text-anchor": "middle" });
    });
    var 점 = [];
    이익.forEach(function (k, i) { var x = 찾(k); if (x) { 점.push([X(i), Yi(x.값), x, i]); } });
    el("path", { d: 점.map(function (p, j) { return (j ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" "), "class": "lg-line on lg-이익" }, s);
    점.forEach(function (p) {
      var c = el("circle", { cx: p[0], cy: p[1], r: 4, "class": "lg-dot" + (열[p[3]].실적 ? " lg-실" : " lg-이익") }, s);
      풀이(띠, c, 열[p[3]].해 + " · 영업이익률 · " + p[2].글);
    });
    점.filter(function (p) { return 열[p[3]].실적; }).concat(점.length ? [점[점.length - 1]] : []).forEach(function (p) {
      글(s, p[0], p[1] - 8, p[2].글, { "class": "lg-t lg-값작", "text-anchor": "middle" });
    });
    글(s, L, T - 8, "선: 영업이익률(회색 점은 지난 실적) · 막대: " + ((그.판가[0] || {}).이름 || "") + " 판매단가 변동률", { "class": "lg-t lg-범례" });
  }

  /* (나) 토네이도 */
  function 토네이도(곳) {
    var 몸 = 곳.querySelector(".lg-몸"), 띠 = 곳.querySelector(".lg-풀이");
    비우기(몸);
    var 줄 = 그.토네이도, 기 = 찾(그.토네이도기준);
    if (!줄.length || !기) { return; }
    var W = 720, 줄높 = 30, T = 30, H = T + 줄높 * 줄.length + 16, L = 240, R = 150;
    var s = 판(W, H); 몸.appendChild(s);
    var 모든 = [기.값];
    줄.forEach(function (x) { [x.하, x.상].forEach(function (k) { var v = 찾(k); if (v) { 모든.push(v.값); } }); });
    var r = 끝값(모든);
    function X(v) { return L + (W - L - R) * (v - r[0]) / ((r[1] - r[0]) || 1); }
    el("line", { x1: X(기.값), x2: X(기.값), y1: T - 10, y2: H - 8, "class": "lg-기준" }, s);
    글(s, X(기.값), T - 14, "기준 " + 기.글, { "class": "lg-t lg-값", "text-anchor": "middle" });
    글(s, W - R + 10, T - 14, "비관 · 낙관", { "class": "lg-t lg-범례" });
    줄.forEach(function (x, i) {
      var y = T + 줄높 * i + 6, 하 = 찾(x.하), 상 = 찾(x.상);
      if (!하 || !상) { return; }
      글(s, L - 8, y + 13, x.이름.length > 22 ? "…" + x.이름.slice(x.이름.length - 21) : x.이름, { "class": "lg-t lg-이름", "text-anchor": "end" });
      [[하, "비관", "lg-비관"], [상, "낙관", "lg-낙관"]].forEach(function (z) {
        var a = Math.min(X(z[0].값), X(기.값)), b = Math.max(X(z[0].값), X(기.값));
        var e = el("rect", { x: a, y: y, width: Math.max(1, b - a), height: 18, "class": "lg-bar " + z[2] }, s);
        풀이(띠, e, x.이름 + " · " + z[1] + " 값으로 바꾸면 " + z[0].글);
      });
      글(s, W - R + 10, y + 13, 하.글 + " · " + 상.글, { "class": "lg-t lg-값작" });
    });
  }

  /* (다) 가치 브리지 폭포 */
  function 브리지(곳) {
    var 몸 = 곳.querySelector(".lg-몸"), 띠 = 곳.querySelector(".lg-풀이");
    비우기(몸);
    var 줄 = (그.브리지[상태.브리지] || []).filter(function (x) { return x.종 !== "주당"; });
    var 주 = (그.브리지[상태.브리지] || []).filter(function (x) { return x.종 === "주당"; })[0];
    var W = 720, H = 330, L = 20, R = 20, T = 30, B = 74, n = 줄.length;
    var s = 판(W, H); 몸.appendChild(s);
    var 누 = 0, 칸 = [];
    줄.forEach(function (x) {
      var v = 찾(x.키); if (!v) { return; }
      var a, b;
      if (x.종 === "시작" || x.종 === "끝" || x.종 === "소계") { a = 0; b = v.값; 누 = v.값; }
      else { var d = x.종 === "뺌" ? -Math.abs(v.값) : v.값; a = 누; b = 누 + d; 누 = b; }
      칸.push([x, v, a, b]);
    });
    var 모든 = []; 칸.forEach(function (c) { 모든.push(c[2], c[3]); });
    var r = 끝값(모든.concat([0]));
    function Y(v) { return T + (H - T - B) * (1 - (v - r[0]) / ((r[1] - r[0]) || 1)); }
    var w = (W - L - R) / 칸.length;
    칸.forEach(function (c, i) {
      var x0 = L + w * i + w * 0.15, y1 = Y(Math.max(c[2], c[3])), y2 = Y(Math.min(c[2], c[3]));
      var 종 = c[0].종 === "시작" || c[0].종 === "끝" || c[0].종 === "소계" ? "lg-합" : (c[3] < c[2] ? "lg-내림" : "lg-오름");
      var e = el("rect", { x: x0, y: y1, width: w * 0.7, height: Math.max(1, y2 - y1), "class": "lg-bar " + 종 }, s);
      풀이(띠, e, c[0].이름 + " · " + c[1].글);
      글(s, x0 + w * 0.35, y1 - 5, c[1].글, { "class": "lg-t lg-값작", "text-anchor": "middle" });
      var 이 = c[0].이름, t = 글(s, x0 + w * 0.35, H - B + 16, "", { "class": "lg-t lg-이름작", "text-anchor": "middle" });
      var 쪼 = 이.length > 9 ? [이.slice(0, Math.ceil(이.length / 2)), 이.slice(Math.ceil(이.length / 2))] : [이];
      쪼.forEach(function (p, j) { var ts = el("tspan", { x: x0 + w * 0.35, dy: j ? 13 : 0 }, t); ts.textContent = p; });
    });
    el("line", { x1: L, x2: W - R, y1: Y(0), y2: Y(0), "class": "lg-0" }, s);
    var 주값 = 찾(주 && 주.키);
    곳.querySelector(".lg-설명").textContent = 상태.브리지 + " 시나리오. 영업가치에서 주주가치까지 더하고 뺀 항목입니다" + (주값 ? ". 주당가치는 " + 주값.글 + "입니다." : ".");
  }

  /* (라) 열지도 */
  function 열지도(곳) {
    var 몸 = 곳.querySelector(".lg-몸"), 띠 = 곳.querySelector(".lg-풀이"), J = 그.열지도;
    비우기(몸);
    if (!J) { return; }
    var 행 = J.세로.length, 열 = J.가로.length, 기 = 찾(J.기준);
    var W = 720, L = 110, T = 46, 칸W = (W - L - 10) / 열, 칸H = 40, H = T + 칸H * 행 + 10;
    var s = 판(W, H); 몸.appendChild(s);
    var 모든 = []; J.값.forEach(function (r) { r.forEach(function (k) { var v = 찾(k); if (v) { 모든.push(v.값); } }); });
    var r = 끝값(모든);
    글(s, L + (W - L) / 2, 14, J.가로이름 + "(가로) · " + J.세로이름 + "(세로)", { "class": "lg-t lg-범례", "text-anchor": "middle" });
    J.가로.forEach(function (k, j) { var v = 찾(k); if (v) { 글(s, L + 칸W * (j + 0.5), T - 8, v.글, { "class": "lg-t lg-값작", "text-anchor": "middle" }); } });
    J.세로.forEach(function (k, i) { var v = 찾(k); if (v) { 글(s, L - 8, T + 칸H * (i + 0.5) + 4, v.글, { "class": "lg-t lg-값작", "text-anchor": "end" }); } });
    J.값.forEach(function (row, i) {
      row.forEach(function (k, j) {
        var v = 찾(k); if (!v) { return; }
        var t = (v.값 - r[0]) / ((r[1] - r[0]) || 1);
        var 색 = "hsl(" + (196 - 0 * t) + "," + Math.round(30 + 40 * t) + "%," + Math.round(92 - 44 * t) + "%)";
        var e = el("rect", { x: L + 칸W * j + 1, y: T + 칸H * i + 1, width: 칸W - 2, height: 칸H - 2, fill: 색,
          "class": "lg-칸" + (기 && Math.abs(v.값 - 기.값) < 1e-9 * Math.max(1, Math.abs(기.값)) ? " lg-기준칸" : "") }, s);
        var 가 = 찾(J.가로[j]), 세 = 찾(J.세로[i]);
        풀이(띠, e, J.가로이름 + " " + (가 ? 가.글 : "") + " · " + J.세로이름 + " " + (세 ? 세.글 : "") + " · 주당가치 " + v.글);
        글(s, L + 칸W * (j + 0.5), T + 칸H * (i + 0.5) + 4, v.글, { "class": "lg-t lg-칸글" + (t > 0.6 ? " lg-흰" : ""), "text-anchor": "middle" });
      });
    });
  }

  /* 판매단가를 나누지 않은 회사의 매출 절. 경로 그림을 매출 탭에 고정해 그린다 */
  function 매출길그리기(곳) { var 앞 = 상태.경로; 상태.경로 = "매출"; 경로그리기(곳); 상태.경로 = 앞; }

  var 그리개 = { 매출길: 매출길그리기, 경로: 경로그리기, 판가: 판가그리기, 토네이도: 토네이도, 브리지: 브리지, 열지도: 열지도 };
  var 이름 = { 비관: "비관", 기준: "기준", 낙관: "낙관" };

  function 다시() {
    document.querySelectorAll("[data-레터그림]").forEach(function (곳) {
      var 종 = 곳.getAttribute("data-레터그림");
      var 단 = 곳.querySelector(".lg-단추");
      if (단 && (종 === "경로" || 종 === "판가" || 종 === "매출길")) {
        단추들(단, 시들.map(function (x) { return [x, 이름[x]]; }), 상태.시, function (x) { 상태.시 = x; 다시(); });
      }
      if (단 && 종 === "브리지") {
        단추들(단, 시들.map(function (x) { return [x, 이름[x]]; }), 상태.브리지, function (x) { 상태.브리지 = x; 다시(); });
      }
      var 탭 = 곳.querySelector(".lg-탭");
      if (탭 && 종 === "경로") {
        var 목 = [["매출", "매출"], ["이익률", "영업이익률"], ["FCFF", "FCFF"]];
        if (그.판가.length) { 목.push(["판가", "판매단가 변동률"]); }
        단추들(탭, 목, 상태.경로, function (x) { 상태.경로 = x; 다시(); });
      }
      그리개[종](곳);
    });
  }

  /* 검사용: 모든 시나리오 · 탭을 돌며 그림에 찍힌 글과 풀이 글을 모은다(레터쪽.py 가 장부 글과 맞댄다) */
  function 글모음() {
    var 낸 = [], 옛 = JSON.parse(JSON.stringify(상태));
    var 탭들 = ["매출", "이익률", "FCFF"].concat(그.판가.length ? ["판가"] : []);
    시들.forEach(function (시) {
      탭들.forEach(function (탭) {
        상태.시 = 시; 상태.경로 = 탭; 상태.브리지 = 시; 다시();
        document.querySelectorAll("[data-레터그림] text").forEach(function (t) { 낸.push(t.textContent); });
        document.querySelectorAll("[data-레터그림] [data-풀이]").forEach(function (t) { 낸.push(t.getAttribute("data-풀이")); });
        document.querySelectorAll("[data-레터그림] .lg-설명").forEach(function (t) { 낸.push(t.textContent); });
      });
    });
    상태 = 옛; 다시();
    return 낸;
  }
  window.레터그림판 = { 다시: 다시, 글모음: 글모음, 상태: function () { return 상태; } };
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", 다시); } else { 다시(); }
}());
