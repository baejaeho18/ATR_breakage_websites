(function(css){function add(){var r=document.head||document.documentElement;if(!r)return false;var s=document.createElement('style');s.textContent=css;r.appendChild(s);return true}
 if(!add()){var mo=new MutationObserver(function(){if(add())mo.disconnect()});mo.observe(document,{childList:true,subtree:true});}
 document.addEventListener('DOMContentLoaded',function(){add()});})(__CSS__);
