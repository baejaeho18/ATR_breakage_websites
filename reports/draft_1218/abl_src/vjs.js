(function(){
  // video.js: ad plugins (ima / ads / vast) as no-ops so player setup does not throw, and a
  // click fallback that starts playback from the poster / play control
  function plug(vjs){try{['ima','ads','vastClient','vast','contribAds','imaDai','adScheduler'].forEach(function(n){
    if(!vjs.getPlugin||!vjs.getPlugin(n)){var f=function(){var o={initializeAdDisplayContainer:function(){},requestAds:function(){},addEventListener:function(){},setContentWithAdTag:function(){},playAdBreak:function(){},changeAdTag:function(){},getAdsManager:function(){return null},getAdsLoader:function(){return null}};this[n]=Object.assign(function(){return o},o);return o};try{vjs.registerPlugin?vjs.registerPlugin(n,f):vjs.plugin(n,f)}catch(e){}}});}catch(e){}}
  if(window.videojs)plug(window.videojs);else{var v;try{Object.defineProperty(window,'videojs',{configurable:true,get:function(){return v},set:function(x){v=x;try{plug(x)}catch(e){}}})}catch(e){}}
  document.addEventListener('click',function(e){
    var t=e.target&&e.target.closest&&e.target.closest('.vjs-poster,.vjs-big-play-button,.vjs-play-control');if(!t)return;
    var root=t.closest('.video-js');if(!root)return;
    setTimeout(function(){var vid=root.querySelector('video');
      if(vid&&!vid.paused)return;
      try{var p=window.videojs&&(videojs.getPlayer?videojs.getPlayer(root):null)||(root.player);if(p&&p.play){p.play();}}catch(x){}
      try{if(vid&&vid.paused){vid.muted=true;var pr=vid.play();if(pr&&pr.catch)pr.catch(function(){})}}catch(x){}
      root.classList.add('vjs-has-started');root.classList.toggle('vjs-playing',true);root.classList.toggle('vjs-paused',false);
      var po=root.querySelector('.vjs-poster');if(po)po.classList.add('vjs-hidden');
    },150);
  },true);
})();
