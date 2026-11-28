(function(){
var data=JSON.parse(document.getElementById('init').textContent),conds=JSON.parse(document.getElementById('conds').textContent),cur=0;
var S=['M','A','E'],L={M:'Morning',A:'Afternoon',E:'Evening'},$=function(s){return document.querySelector(s)};
function blank(){var s={};S.forEach(function(k){s[k]={cloud:'',sig:'',rain:''}});return s}
function sync(){var n=+$('#ndays').value;while(data.days.length<n)data.days.push({date:'',places:[]});data.days.length=n;if(cur>=n)cur=n-1}
function el(h){var d=document.createElement('div');d.innerHTML=h;return d.firstChild}
function opts(v){return '<option value=""></option>'+conds.map(function(c){return '<option'+(c===v?' selected':'')+'>'+c+'</option>'}).join('')}
function esc(s){return String(s==null?'':s).replace(/"/g,'&quot;')}
function render(){sync();var tabs=$('#daytabs');tabs.innerHTML='';data.days.forEach(function(d,i){var b=el('<button type="button" class="'+(i===cur?'on':'')+'">Day '+(i+1)+'</button>');b.onclick=function(){save();cur=i;render()};tabs.appendChild(b)});
 var day=data.days[cur],box=$('#places');box.innerHTML='<label>Date</label><input type="date" id="dday" value="'+esc(day.date)+'">';
 day.places.forEach(function(p,pi){var h='<div class="place" data-i="'+pi+'"><div class="rowbar"><input class="pn" placeholder="Place" value="'+esc(p.name)+'"><input class="mn" placeholder="Min °C" style="width:90px" value="'+esc(p.min)+'"><input class="mx" placeholder="Max °C" style="width:90px" value="'+esc(p.max)+'"><button type="button" class="btn red sm rm">Remove</button></div><div class="slots">';
  S.forEach(function(k){var s=p.slots[k];h+='<div data-k="'+k+'"><b>'+L[k]+'</b><select class="c">'+opts(s.cloud)+'</select><input class="g" placeholder="Significant weather" value="'+esc(s.sig)+'"><input class="r" placeholder="Rain probability" value="'+esc(s.rain)+'"></div>'});
  var n=el(h+'</div></div>');n.querySelector('.rm').onclick=function(){save();day.places.splice(pi,1);render()};box.appendChild(n)});
 var cd=$('#copyday');cd.innerHTML=data.days.map(function(_,i){return '<option value="'+i+'">Day '+(i+1)+'</option>'}).join('')}
function save(){var day=data.days[cur];if(!day)return;var dd=$('#dday');if(dd)day.date=dd.value;day.places=[].slice.call(document.querySelectorAll('.place')).map(function(n){var p={name:n.querySelector('.pn').value,min:n.querySelector('.mn').value,max:n.querySelector('.mx').value,slots:{}};
 S.forEach(function(k){var b=n.querySelector('[data-k="'+k+'"]');p.slots[k]={cloud:b.querySelector('.c').value,sig:b.querySelector('.g').value,rain:b.querySelector('.r').value}});return p})}
$('#ndays').value=Math.max(1,Math.min(7,data.days.length||1));$('#ndays').onchange=function(){save();render()};
$('#addplace').onclick=function(){save();data.days[cur].places.push({name:'',min:'',max:'',slots:blank()});render()};
$('#copyon').onchange=function(){$('#copybox').hidden=!this.checked};
$('#copygo').onclick=function(){save();var src=$('#copysrc').value,di=+$('#copyday').value,go=function(days){var from=days[di];if(!from){alert('That day does not exist in the source');return}
 data.days[cur].places=JSON.parse(JSON.stringify(from.places));render()};
 if(!src)go(data.days);else fetch('/forecasts/'+src+'/data.json',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){go(j.days||[])})};
$('#fcform').addEventListener('submit',function(){save();$('#fcdata').value=JSON.stringify(data)});
render();
})();
