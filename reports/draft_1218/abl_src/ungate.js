(function(){
  function sweep(){
    var W=innerWidth,H=innerHeight,b=document.body,de=document.documentElement;
    if(!b)return;
    document.querySelectorAll('body *').forEach(function(e){
      var cs=getComputedStyle(e);
      if(cs.position!=='fixed'&&cs.position!=='absolute')return;
      var r=e.getBoundingClientRect(); if(r.width*r.height<0.5*W*H)return;
      if(!(+cs.zIndex>10))return;
      if(e.querySelector('main,article,nav,header,footer'))return;
      e.style.setProperty('display','none','important');
    });
    [de,b].forEach(function(x){var cs=getComputedStyle(x);
      if(cs.overflow==='hidden'||cs.overflowY==='hidden'){x.style.setProperty('overflow','auto','important');x.style.setProperty('overflow-y','auto','important');}
      if(cs.position==='fixed')x.style.setProperty('position','static','important');
      if(cs.visibility==='hidden')x.style.setProperty('visibility','visible','important');
      if(+cs.opacity<0.1)x.style.setProperty('opacity','1','important');
      x.classList.remove('modal-open','no-scroll','noscroll','overflow-hidden','scroll-lock');
    });
    document.querySelectorAll('[inert]').forEach(function(e){e.removeAttribute('inert')});
    Array.prototype.forEach.call(b.children,function(e){var cs=getComputedStyle(e);
      if(cs.filter&&cs.filter!=='none')e.style.setProperty('filter','none','important');
      if(cs.pointerEvents==='none')e.style.setProperty('pointer-events','auto','important');});
  }
  sweep(); var n=0,t=setInterval(function(){sweep();if(++n>24)clearInterval(t)},500);
})();
