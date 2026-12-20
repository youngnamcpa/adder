/* 레터 쪽 틀을 크롬이 그린 그대로 잰다. `레터쪽.py` 가 쪽 HTML 사본에 붙여 `--dump-dom` 으로 돌린다.
   window.레터쪽모드 = "재기" : 블록마다 높이 · 표 행 높이 · 그림 글자 검사 · 쪽몸 높이
   window.레터쪽모드 = "검사" : 칸 넘침 · 빈 필수 칸 · 그림 · 겹침 · 굵기 · 글꼴 · 쪽마다 보이는 글 · 잎 칸 자리
   결과는 id 가 레터쪽결과 인 pre 요소에 JSON 으로 쓴다. 값을 만들지 않고 재기만 한다. */
(function(){
var mm=96/25.4;
function 끝(o){var p=document.createElement('pre');p.id='레터쪽결과';p.textContent=JSON.stringify(o);document.body.appendChild(p);}
function 숨음(el){for(var e=el;e&&e.nodeType===1;e=e.parentElement){var cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='hidden')return true;}return false;}
function 보이는글(el,빼기){
  var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),a=[],n;
  while((n=w.nextNode())){var p=n.parentElement;if(!p||p.closest('style,script,title,pre#레터쪽결과'))continue;
    if(빼기&&p.closest(빼기))continue; if(숨음(p))continue; a.push(n.nodeValue);}
  return a.join(' ');
}
function 덩이(el){for(var e=el;e;e=e.parentElement){if(e.namespaceURI==='http://www.w3.org/2000/svg'){if(e.tagName==='text')return e;continue;}
  var d=getComputedStyle(e).display;if(d!=='inline'&&d!=='contents')return e;}return null;}
function 숫자보는글(el,빼기){
  /* 숫자 마디용 글: 같은 덩이(블록 요소 · SVG text) 안의 글 조각은 붙이고, 덩이가 바뀌면 줄을 바꾼다(칸끼리 단위가 붙지 않게) */
  var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),a=[],n,앞=null;
  while((n=w.nextNode())){var p=n.parentElement;if(!p||p.closest('style,script,title,pre#레터쪽결과'))continue;
    if(빼기&&p.closest(빼기))continue; if(숨음(p))continue; var d=덩이(p); if(앞!==null&&d!==앞)a.push('\n'); 앞=d; a.push(n.nodeValue);}
  return a.join('');
}
function 둥(v){return Math.round(v*100)/100;}
function 그림검사(svg){
  var 걸=[],최소=99,sr=svg.getBoundingClientRect(),vb=svg.viewBox&&svg.viewBox.baseVal,s=(vb&&vb.width)?sr.width/vb.width:1;
  var ts=[].slice.call(svg.querySelectorAll('text')).filter(function(t){return t.textContent.trim();});
  var 상자=ts.map(function(t){var r=t.getBoundingClientRect(),k=r.height*0.18;return [t,{left:r.left,right:r.right,top:r.top+k,bottom:r.bottom-k}];});
  ts.forEach(function(t){var fs=parseFloat(getComputedStyle(t).fontSize);var pt=fs*s*72/96;if(pt<최소)최소=pt;});
  if(최소<6)걸.push('그림 글자 '+최소.toFixed(1)+'pt < 6pt');
  상자.forEach(function(x){var r=x[1];if(r.left<sr.left-0.5||r.right>sr.right+0.5||r.top<sr.top-0.5||r.bottom>sr.bottom+0.5)걸.push('그림 글자가 그림 틀 밖 「'+x[0].textContent.trim().slice(0,14)+'」');});
  for(var i=0;i<상자.length;i++)for(var j=i+1;j<상자.length;j++){var a=상자[i][1],b=상자[j][1];
    if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)걸.push('그림 글자 겹침 「'+상자[i][0].textContent.trim().slice(0,10)+'」 / 「'+상자[j][0].textContent.trim().slice(0,10)+'」');}
  var rs=[].slice.call(svg.querySelectorAll('rect')).map(function(r){return r.getBoundingClientRect();}).filter(function(r){return r.width>2&&r.height>2&&r.width<sr.width*0.9;});
  상자.forEach(function(x){if(!x[0].classList.contains('viz-value'))return;var a=x[1];rs.forEach(function(b){if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)걸.push('그림 값 글자와 막대 겹침 「'+x[0].textContent.trim().slice(0,10)+'」');});});
  return {최소pt:둥(최소===99?0:최소),걸림:걸};
}
function 재기(){
  var o={쪽몸:0,조각:{},끝넘침:null};
  var 몸=document.querySelector('.재기기준 .쪽몸');if(몸)o.쪽몸=몸.clientHeight;
  document.querySelectorAll('[data-재기]').forEach(function(el){
    var cs=getComputedStyle(el),h=el.getBoundingClientRect().height+parseFloat(cs.marginBottom||0)+parseFloat(cs.marginTop||0);
    var rec={h:둥(h)};
    if(el.dataset.표==='1'){rec.행=[].map.call(el.querySelectorAll('tbody > tr'),function(r){return 둥(r.getBoundingClientRect().height);});
      var 첫=el.querySelector('table.표 tr');if(첫)rec.열=[].map.call(첫.children,function(c){return 둥(c.getBoundingClientRect().width);});}
    var svgs=el.querySelectorAll('svg.viz');if(svgs.length)rec.그림=[].map.call(svgs,그림검사);
    o.조각[el.dataset.재기]=rec;});
  var 끝몸=document.querySelector('.재기끝 .끝몸');if(끝몸)o.끝넘침=둥(끝몸.scrollHeight-끝몸.clientHeight);
  끝(o);
}
function 검사(){
  var 걸=[],칸=[],쪽=[],굵기={},글꼴=[];
  document.fonts.forEach(function(f){글꼴.push(f.family+' '+f.weight+' '+f.status);});
  document.querySelectorAll('body *').forEach(function(el){if(el.closest('pre#레터쪽결과'))return;var w=getComputedStyle(el).fontWeight;굵기[w]=(굵기[w]||0)+1;});
  document.querySelectorAll('section.쪽').forEach(function(sec){
    var pr=sec.getBoundingClientRect(),n=+sec.dataset.쪽;
    var 잎=[];
    sec.querySelectorAll('[data-칸]').forEach(function(el){
      var r=el.getBoundingClientRect(),이름=el.dataset.칸;
      var 세로=el.scrollHeight-el.clientHeight,가로=el.scrollWidth-el.clientWidth;
      var t=보이는글(el).trim(),빈=el.querySelectorAll('.빈값').length,잎인가=!el.querySelector('[data-칸]');
      var rec={칸:이름,자리mm:[둥((r.left-pr.left)/mm),둥((r.top-pr.top)/mm),둥((r.right-pr.left)/mm),둥((r.bottom-pr.top)/mm)],
               자수:t.replace(/\s/g,'').length,세로넘침px:세로,가로넘침px:가로,빈값:빈,잎:잎인가};
      칸.push(Object.assign({쪽:n},rec));
      if(잎인가)잎.push(rec.자리mm);
      if(세로>1)걸.push('칸 넘침(세로 '+세로+'px): '+n+'쪽 '+이름);
      if(가로>1)걸.push('칸 넘침(가로 '+가로+'px): '+n+'쪽 '+이름);
      if(el.dataset.필수&&!t&&!el.querySelector('svg'))걸.push('빈 필수 칸: '+n+'쪽 '+이름);
      if(빈)걸.push('장부에 없는 키 '+빈+'개: '+n+'쪽 '+이름);
    });
    var 꼬=sec.querySelector('.꼬리'),몸=sec.querySelector('.쪽몸');
    if(꼬&&몸&&몸.getBoundingClientRect().bottom>꼬.getBoundingClientRect().top+0.5)걸.push('본문과 꼬리 겹침: '+n+'쪽');
    sec.querySelectorAll('.쪽몸 *').forEach(function(el){var r=el.getBoundingClientRect();if(!r.width||!r.height)return;
      if(r.right>pr.right+0.5||r.left<pr.left-0.5)걸.push('쪽 밖(가로): '+n+'쪽 '+(el.getAttribute('class')||el.tagName));});
    sec.querySelectorAll('svg.viz').forEach(function(svg){그림검사(svg).걸림.forEach(function(g){걸.push(g+': '+n+'쪽');});});
    sec.querySelectorAll('.쪽몸, .흐름, .두단, .세칸, .띠몸, .본몸').forEach(function(p){
      var k=[].slice.call(p.children).map(function(c){return [c,c.getBoundingClientRect()];});
      for(var i=0;i<k.length;i++)for(var j=i+1;j<k.length;j++){var a=k[i][1],b=k[j][1];
        if(a.width&&b.width&&a.height&&b.height&&a.left<b.right-0.5&&b.left<a.right-0.5&&a.top<b.bottom-0.5&&b.top<a.bottom-0.5)
          걸.push('겹침: '+n+'쪽 '+k[i][0].getAttribute('class')+' / '+k[j][0].getAttribute('class'));}});
    var 블록=[].map.call(sec.querySelectorAll('[data-블록]'),function(e){return e.dataset.블록;});
    var 절=[].map.call(sec.querySelectorAll('[data-절머리]'),function(e){return e.dataset.절머리;});
    var 차례=[].map.call(sec.querySelectorAll('[data-차례절]'),function(e){return [e.dataset.차례절,+e.dataset.차례쪽];});
    var 요약=[].map.call(sec.querySelectorAll('.요약 li'),function(e){return 보이는글(e);});
    쪽.push({쪽:n,틀:sec.dataset.틀,폭mm:둥(pr.width/mm),높이mm:둥(pr.height/mm),글:보이는글(sec),
            숫자글:숫자보는글(sec,'[data-틀숫자], [data-눈금]'),눈금글:[].map.call(sec.querySelectorAll('[data-눈금]'),function(e){return e.textContent;}),
            잎:잎,블록:블록,절머리:절,차례:차례,요약:요약});
  });
  끝({걸림:걸,칸:칸,쪽:쪽,굵기:굵기,글꼴:글꼴});
}
document.fonts.ready.then(function(){
  var 모두=[];document.fonts.forEach(function(f){모두.push(f.load().catch(function(){}));});
  return Promise.all(모두);
}).then(function(){ if(window.레터쪽모드==='재기')재기(); else 검사(); });
})();
