(function(){
var $=function(s){return document.querySelector(s)},editors={};
var form=$('#folderform');if(!form)return;
if(window.ClassicEditor){document.querySelectorAll('textarea.rich').forEach(function(t){ClassicEditor.create(t).then(function(e){editors[t.id]=e}).catch(function(){})})}
function setText(id,text){var esc=text.replace(/&/g,'&amp;').replace(/</g,'&lt;');if(editors[id])editors[id].setData('<pre>'+esc+'</pre>');else{var t=document.getElementById(id);if(t)t.value=text}}
var route={};
function loadRoute(id){if(!id){return}fetch('/folders/api/route/'+id+'/',{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){route=j;
 var dl=$('#dl-dest');if(dl)dl.innerHTML=j.destinations.map(function(d){return '<option value="'+d.label+'">'}).join('');fillFlights()})}
function fillFlights(){var dl=$('#dl-flights'),dest=$('#id_destination');if(!dl||!dest||!route.destinations)return;
 var d=route.destinations.filter(function(x){return x.label===dest.value})[0];dl.innerHTML=(d?d.flights:[]).map(function(f){return '<option value="'+f+'">'}).join('')}
var sec=$('#id_sector');if(sec){sec.onchange=function(){loadRoute(sec.value)};if(sec.value)loadRoute(sec.value)}
var dest=$('#id_destination');if(dest){dest.oninput=dest.onchange=fillFlights}
document.querySelectorAll('[data-fetch]').forEach(function(b){b.onclick=function(){var k=b.dataset.fetch,u,target;
 if(k==='sector'){var id=(sec&&sec.value)||($('#tafsector')&&$('#tafsector').value);if(!id){alert('Select the route first');return}u='/folders/api/weather/?kind=taf&sector='+id;target='id_enroute_taf'}
 else{u='/folders/api/weather/?kind='+k+'&icao='+$('#icao').value;target=b.dataset.target}
 b.disabled=true;fetch(u,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){setText(target,j.text||'No report available')}).catch(function(){alert('Could not fetch the report')}).finally(function(){b.disabled=false})}});
// bulk create: one row per flight
var tbl=$('#flights');if(tbl){
 var add=function(t,d,f){var r=tbl.insertRow();r.innerHTML='<td><input type="datetime-local" name="dep_time" value="'+(t||'')+'"></td><td><input name="destination" list="dl-dest" value="'+(d||'')+'"></td><td><input name="flight_no" value="'+(f||'')+'"></td><td><button type="button" class="btn red sm">×</button></td>';
  r.querySelector('button').onclick=function(){r.remove()}};
 $('#addflight').onclick=function(){add()};add();
 $('#fillall').onclick=function(){if(!route.destinations){alert('Select the route first');return}[].slice.call(tbl.rows,1).forEach(function(r){r.remove()});
  route.destinations.forEach(function(d){d.flights.forEach(function(f){add('',d.label,f)})})}}
})();
