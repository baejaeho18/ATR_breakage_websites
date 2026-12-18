(function(){
  document.addEventListener('click',function(e){
    var b=e.target&&e.target.closest&&e.target.closest('.slick-pause-play');if(!b)return;
    setTimeout(function(){
      var s=b.closest('.slick-slider')||document.querySelector('.slick-slider');var paused=b.getAttribute('aria-pressed')==='true'||/play/i.test(b.textContent);
      try{var $=window.jQuery;if($&&s&&$(s).slick){$(s).slick(paused?'slickPlay':'slickPause');}}catch(x){}
      b.setAttribute('aria-pressed',paused?'false':'true');b.classList.toggle('paused',!paused);b.textContent=paused?'Pause':'Play';
      if(s)s.classList.toggle('slick-paused',!paused);
    },150);
  },true);
})();
