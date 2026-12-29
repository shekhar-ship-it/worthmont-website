<script>
/* Drives the "How we choose" and "Strategies" scroll animations on browsers without CSS scroll timelines (older Safari, Firefox). */
(function(){
if(window.CSS&&CSS.supports('animation-timeline','view()')&&!window.__forcePoly)return;
var sec=document.getElementById('filter'),hz=document.getElementById('strategies');
function cl(x){return x<0?0:x>1?1:x}
function rng(p,a,b){return cl((p-a)/(b-a))}
var tiles=[],steps=[],meter,sline,surv,grid,res,rs=[];
if(sec){
  sec.querySelectorAll('.tile.kt').forEach(function(t){var m=(t.getAttribute('style')||'').match(/contain ([\d.]+)% contain ([\d.]+)%/);if(m)tiles.push([t,+m[1],+m[2]]);});
  [[8,11],[17,20],[26,29],[35,38],[44,47]].forEach(function(r,i){var e=sec.querySelector('.st'+(i+1));if(e)steps.push([e,r[0],r[1]]);});
  meter=sec.querySelector('.meter');sline=sec.querySelector('.sline');surv=sec.querySelectorAll('.surv');grid=sec.querySelector('.grid');res=sec.querySelector('.res');
  if(res){res.style.position='absolute';res.style.inset='0';res.style.pointerEvents='none';}
  [['r1',63,72],['r2',66,75],['r3',69,78]].forEach(function(r){var e=sec.querySelector('.'+r[0]);if(e){e.style.pointerEvents='auto';rs.push([e,r[1],r[2]]);}});
}
var track,hzv;
if(hz){hz.style.height='340vh';hzv=hz.querySelector('.hzv');track=hz.querySelector('.track');if(hzv){hzv.style.position='sticky';hzv.style.top='0';hzv.style.height='100vh';hzv.style.overflow='hidden';}}
function meterAt(t){var k=[1,.62,.38,.2,.1,.05];var x=t*5,i=Math.min(4,Math.floor(x));return k[i]+(k[i+1]-k[i])*(x-i);}
function upd(){
  var H=innerHeight;
  if(sec){
    var r=sec.getBoundingClientRect(),p=cl(-r.top/(sec.offsetHeight-H))*100;
    tiles.forEach(function(o){var t=rng(p,o[1],o[2]);o[0].style.opacity=(1-.92*t).toFixed(3);o[0].style.transform='scale('+(1-.1*t).toFixed(3)+')';});
    steps.forEach(function(o){o[0].style.opacity=(.35+.65*rng(p,o[1],o[2])).toFixed(3);});
    var mt=rng(p,9,52);if(meter)meter.style.transform='scaleX('+meterAt(mt).toFixed(3)+')';if(sline)sline.style.transform='scaleY('+mt.toFixed(3)+')';
    var g=rng(p,53,58);surv.forEach(function(e){e.style.boxShadow=g?'0 0 0 3px rgba(143,184,224,'+g+'),0 0 60px rgba(143,184,224,'+(.6*g)+')':'';e.style.transform='scale('+(1+.12*g).toFixed(3)+')';});
    var go=rng(p,60,67);if(grid){grid.style.opacity=(1-go).toFixed(3);grid.style.transform='scale('+(1-.1*go).toFixed(3)+')';grid.style.filter=go?'blur('+(10*go).toFixed(1)+'px)':'';}
    rs.forEach(function(o){var t=rng(p,o[1],o[2]);o[0].style.opacity=t.toFixed(3);o[0].style.transform='translateY('+(80*(1-t)).toFixed(1)+'px)';});
  }
  if(hz&&track){var r2=hz.getBoundingClientRect(),q=rng(cl(-r2.top/(hz.offsetHeight-H))*100,5,95);var max=track.scrollWidth-innerWidth+48;track.style.transform='translateX('+(-max*q).toFixed(1)+'px)';}
}
addEventListener('scroll',upd,{passive:true});addEventListener('resize',upd);upd();
})();
</script>
