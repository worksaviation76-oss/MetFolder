(function(){
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return [].slice.call((r||document).querySelectorAll(s))};
var clock=$('#clock');if(clock){var t=function(){clock.textContent=new Date().toLocaleString('en-GB',{weekday:'long',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'})};t();setInterval(t,1000)}
var menu=$('#menu');if(menu)menu.onclick=function(){$('#side').classList.toggle('open')};
$$('[data-eye]').forEach(function(b){b.onclick=function(){var i=b.parentNode.querySelector('input');i.type=i.type==='password'?'text':'password'}});
var np=$('#np'),cp=$('#cp'),m=$('#pwm');if(np&&cp&&m){var chk=function(){m.textContent=!cp.value?'':(np.value===cp.value?'✓ Passwords match':'✗ Passwords do not match')};np.oninput=cp.oninput=chk}
$$('[data-all]').forEach(function(a){a.onchange=function(){$$('input[name="'+a.dataset.all+'"]').forEach(function(c){c.checked=a.checked})}});
// bell: poll pending airline requests every 10 s, beep on a new one
if(window.PENDING_URL){var last=null,n=$('#bellN');var poll=function(){fetch(window.PENDING_URL,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
 n.textContent=j.count;n.hidden=!j.count;if(last!==null&&j.latest>last){try{var c=new (window.AudioContext||window.webkitAudioContext)(),o=c.createOscillator();o.connect(c.destination);o.frequency.value=880;o.start();setTimeout(function(){o.stop()},250)}catch(e){}}last=j.latest}).catch(function(){})};poll();setInterval(poll,10000)}
// drag-and-drop image boxes with preview and Remove
$$('.dz').forEach(function(z){var box=$('.dzbox',z),inp=$('input[type=file]',z),rm=$('.dzrm',z),prev=$('.dzprev',z),flag=$('input[type=hidden]',z);
 var show=function(f){if(!f)return;prev.src=URL.createObjectURL(f);prev.hidden=false;rm.hidden=false;flag.value=''};
 box.onclick=function(){inp.click()};box.onkeydown=function(e){if(e.key==='Enter')inp.click()};inp.onchange=function(){show(inp.files[0])};
 ['dragenter','dragover'].forEach(function(ev){box.addEventListener(ev,function(e){e.preventDefault();box.classList.add('over')})});
 ['dragleave','drop'].forEach(function(ev){box.addEventListener(ev,function(e){e.preventDefault();box.classList.remove('over')})});
 box.addEventListener('drop',function(e){if(e.dataTransfer.files.length){inp.files=e.dataTransfer.files;show(inp.files[0])}});
 rm.onclick=function(){inp.value='';prev.hidden=true;prev.removeAttribute('src');rm.hidden=true;flag.value='1'}});
})();
