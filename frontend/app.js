let zones=[];
const $=id=>document.getElementById(id);
async function api(path,options={}){const r=await fetch(path,{headers:{'Content-Type':'application/json'},...options});if(!r.ok)throw new Error(await r.text());return r.json();}
function render(){const q=$('search').value.toLowerCase();const shown=zones.filter(z=>JSON.stringify(z).toLowerCase().includes(q));
$('zoneGrid').innerHTML=shown.map(z=>`<article class="card"><span class="badge">${z.status}</span><h3>${z.name}</h3>
<p><b>Crop:</b> ${z.crop}<br><b>Location:</b> ${z.location}<br><b>Grower:</b> ${z.grower}</p>
<p>Moisture <b>${z.moisture}%</b> · ${z.temperature}°C<br>Water need: <b>${z.water_need}</b> · Health: <b>${z.health_score}/100</b></p>
<div class="meter"><i style="width:${z.moisture}%"></i></div><p>Priority: ${z.priority}</p>
<div class="actions"><button onclick="waterZone(${z.id})">Water +15%</button><button onclick="deleteZone(${z.id})">Delete</button></div></article>`).join('')||'<p>No zones found.</p>';}
async function load(){try{const h=await api('/api/health');$('health').textContent=h.status==='healthy'?'● All three tiers connected':'Backend problem';
const s=await api('/api/stats');$('total').textContent=s.total;$('healthy').textContent=s.healthy;$('needsWater').textContent=s.needs_water;
$('critical').textContent=s.critical;$('averageMoisture').textContent=s.average_moisture+'%';
zones=(await api('/api/zones')).zones;render();}catch(e){$('health').textContent='Backend unavailable';}}
async function waterZone(id){await api(`/api/zones/${id}`,{method:'PATCH'});load();}
async function deleteZone(id){await api(`/api/zones/${id}`,{method:'DELETE'});load();}
$('search').addEventListener('input',render);
$('zoneForm').addEventListener('submit',async e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.target));
data.moisture=Number(data.moisture);data.temperature=Number(data.temperature);
try{await api('/api/zones',{method:'POST',body:JSON.stringify(data)});e.target.reset();$('message').textContent='Zone added successfully.';load();}
catch(err){$('message').textContent='Could not add zone.';}});
load();
