const catalog={
 Companion:['Personality','Memories','Expressions','Activity'],
 Robotics:['Servo Controller','Motor Controller','Motion Sequences','Encoder Monitor','Calibration'],
 GPIO:['Digital I/O','Analog Monitor','PWM Generator','I²C Devices','SPI Devices','UART Terminal'],
 Automation:['Rules','Events','Timers','Scheduled Tasks'],
 Modules:['Connected Devices','Installed Drivers','Configuration'],
 Applications:['Installed Apps','Scripts','Developer Tools'],
 Intelligence:['Compute Modules','Local AI Providers','Speech','Vision'],
 System:['Storage','Power','Connectivity','Firmware','Diagnostics']
};
const nav=el('nav'), panel=el('#panel'), desk=el('#desk');
const source='toggle 3; log pulse', driver=['register','light'], address=16;
const tools={
 Robotics:[
 ['servo',{angle:120,speed:30},'move stop jam release reset','Target in degrees, speed in °/s. Release obstruction before reset.'],
 ['motor',{duty:45},'drive brake','Signed drive from −100 to 100%. Brake sets drive to zero.'],
 ['sequence',{name:'wave',points:'110,80,90',ms:800},'save replay cancel jam-yaw release-yaw','Pitch angles or coordinated pitch/yaw pairs, e.g. 110/70,80/120,90/90. Segment duration in ms expands to respect both speed limits. Reset stalls in Servo Controller.'],
 ['encoder',{},'sample zero disconnect reconnect','1024 ticks per shaft revolution.'],
 ['calibrate',{min:10,max:165,offset:5,home:90},'apply','All values in degrees. Offset = raw − joint.']
 ],
 GPIO:[
 ['digital',{pin:2,value:1,source:3},'read output input wire capture stuck-low repair release','Wire makes this pin follow the source pin. Capture measures four PWM cycles on a wired input. Release before changing ownership.'],
 ['analog',{mv:1650},'sample','Drive ADC0 with 0–3300 mV. High threshold 1650 mV.'],
 ['pwm',{pin:4,hz:500,duty:25},'generate release','Duty in %. Two cycles sampled below.'],
 ['i2c',{address,register:4,count:2,hex:'AB CD'},'scan read write','Decimal 7-bit address and register. Light register 4 follows ADC0.'],
 ['spi',{cs:0,mode:0,register:10,count:2,hex:'A4 1B'},'write read','256-byte EEPROM · CS 0 · mode 0.'],
 ['uart',{baud:115200,message:'ADC?',period_ms:250},'send stream stop drain','Sensor console · 8N1. Send HELP for commands. Stream polls at the selected interval. Drain reads and clears the last 16 frames. Dropped counts missed samples and overflow since start.']
 ],
 Automation:[
 ['rule',{name:'lamp',event:'high',source:'pin 3 1'},'save stop start remove','Trigger on low, high, light, pin2_1 or a named event.'],
 ['event',{name:'high'},'publish','Deliver to all active subscribers.'],
 ['timer',{name:'pulse',ms:1000,source},'save stop start remove','Periodic interval in milliseconds.'],
 ['schedule',{name:'alarm',at:'date',source:'pin 7 1'},'save stop start remove','One execution at local date and time.']
 ],
 Modules:[
 ['devices',{address:32,driver},'scan attach detach','7-bit bus addresses 8–119.'],
 ['driver',{driver},'install remove','Bind a register bank or a light sensor. Detach before removal.'],
 ['config',{address,gain:2},'enable disable','Light gain 1–8. Check register 4 in GPIO.']
 ],
 Applications:[
 ['app',{name:'blink',ms:1000,source},'install start stop update remove','Independent virtual tasks. Board inventory below.'],
 ['script',{name:'blink',source},'run save open delete','Local command files. Use pin, toggle, servo, motor or log.'],
 ['compile',{source},'compile run','Separate commands with semicolons. Check compiled operations before running.']
 ],
 Intelligence:[
 ['compute',{},'cpu compact','Local model profiles. Compact uses one thread and a smaller context.'],
 ['ask',{message:'Introduce yourself in one sentence.'},'ask clear','Local inference only. Responses cannot issue hardware commands.'],
 ['speech',{message:'Domino, look at me.'},'speak listen cancel','Synthesize locally, or record a short command with the computer microphone.'],
 ['vision',{threshold:160,x:10,y:12},'capture analyze camera','32×32 grayscale. Locate a bright subject or analyze an image file.']
 ],
 System:[
 ['storage',{name:'blink',source},'inspect save open delete','Virtual device files. Live UNO Q storage below.'],
 ['power',{load_ma:0},'load on off reset','Virtual 1 A supply. Apply an external load in mA. After a trip apply 0 mA, reset, then switch on.'],
 ['connect',{},'connect disconnect','Virtual control link. Automation remains local.'],
 ['firmware',{target:1,source:'pin 8 1; log boot'},'backup flash restore','Virtual boot programs only. 0 service, 1 user. No physical flash.'],
 ['diagnostics',{},'inspect','Virtual faults and live UNO Q report.']
 ]
};
let revision=0;
const node=(tag,parent,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;parent.append(n);return n};
async function api(path,data){
 const r=await fetch('/'+path,{method:'POST',headers:{'X-Domino':'ACTION_TOKEN'},body:data?JSON.stringify(data):undefined});
 if(!r.ok)throw Error('Session changed. Refresh this tab.');
 const j=await r.json();if(j.error)throw Error(j.error);return j
}
const lab=v=>api('lab',v.op==='ask'?{...v,target:sessionStorage.getItem('domino-compute')||'desktop'}:v);
function plot(canvas,values,min,max){
 const c=canvas.getContext('2d');c.clearRect(0,0,480,90);
 c.strokeStyle='#97ffd5';c.lineWidth=2;c.beginPath();
 values.forEach((v,i)=>c.lineTo(4+i*472/Math.max(1,values.length-1),85-80*(v-min)/(max-min||1)));c.stroke()
}
function fieldsIn(container,fields){
 for(const [key,initial] of Object.entries(fields)){
 const label=node('label',container,key);
 const field=node(Array.isArray(initial)?'select':key==='source'&&typeof initial==='string'?'textarea':'input',label);
 field.id='f-'+key;
 if(Array.isArray(initial))for(const value of initial)node('option',field,value);
 else if(initial==='date'){field.type='datetime-local';field.step=1;field.value=new Date(Date.now()+60000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,19)}
 else{if(typeof initial==='number')field.type='number';field.value=initial}
 }
 return ()=>Object.fromEntries(Object.keys(fields).map(k=>{
 const input=el('#f-'+k);return [k,input.type==='number'?input.valueAsNumber:input.type==='datetime-local'?new Date(input.value).getTime():input.value]
 }))
}
function openTool(group,index){
 if(revision)stopAudio();const rev=++revision;
 for(const [i,b] of [...el('#tabs').children].entries())b.setAttribute('aria-pressed',String(i===index));
 const [op,fields,actions,hint]=tools[group][index];
 const area=el('#work');area.replaceChildren();
 if(op==='compute'){
 const label=node('label',area,'Inference preference for this tab ');
 const route=node('select',label);route.id='compute-target';
 node('option',route,'This computer').value='desktop';
 node('option',route,'UNO Q with desktop fallback').value='uno-q';
 route.value=sessionStorage.getItem('domino-compute')||'desktop';
 route.onchange=()=>sessionStorage.setItem('domino-compute',route.value);
 node('p',area,'UNO Q mode sends your question, relevant notes and recent conversation over USB. The next request retries the board after a failure. Both targets run local llama.cpp.');
 }
 if(['digital','diagnostics','storage','power'].includes(op)){
 const gpio=op==='digital',sec=node('section',area);sec.id='linux';
 node('small',sec,'LIVE · UNO Q');
 node('h2',sec,gpio?'Linux GPIO ownership':'Board health');
 node('p',sec,gpio?'Linux chip offsets are separate from Arduino header numbers. Unclaimed lines may have board functions. Read only.':'Kernel temperatures and filesystem capacity. Rail voltage and current are unmeasured.');
 const button=node('button',sec,'Read board'),report=node('pre',sec);
 report.style.maxHeight='17em';report.style.overflow='auto';
 button.onclick=async()=>{
 button.disabled=true;report.textContent='Reading board…';
 try{const r=await api(gpio?'lines':'health');report.textContent=r.report||'Board or domino-inspect unavailable'}
 catch(e){report.textContent=e.message}finally{button.disabled=false}
 };button.click()
 }
 if(['devices','driver','diagnostics','connect','i2c','spi','uart'].includes(op)){
 const live=node('section',area);live.id='inventory';
 node('small',live,'LIVE · UNO Q');
 node('h2',live,'Board interfaces');
 const button=node('button',live,'Refresh interfaces'),status=node('p',live),list=node('table',live);
 const option=node('label',live,' Watch for changes every 3 seconds '),watch=node('input',option);
 watch.type='checkbox';watch.id='watch-devices';
 const changes=node('ol',live);changes.id='device-changes';
 let last=null,timer;
 const log=text=>{const entry=node('li',changes,new Date().toLocaleTimeString()+' · '+text);changes.prepend(entry);if(changes.children.length>12)changes.lastChild.remove()};
 const schedule=()=>{clearTimeout(timer);if(watch.checked&&rev===revision)timer=setTimeout(()=>{if(rev===revision)button.click()},3000)};
 watch.onchange=schedule;
 node('p',live,'Permissions apply to the ADB account. A Linux interface or driver alone does not confirm an attached accessory. No bus probes are sent.');
 button.onclick=async()=>{
 clearTimeout(timer);button.disabled=true;status.textContent='Reading UNO Q…';
 try{
 const info=await api('inventory');
 if(!info.rows)throw Error('Board offline or identity unconfirmed');
 const current=new Map(info.rows.map(([kind,id,value])=>[kind+' '+id,value]));
 if(last){
 for(const [key,value] of current)if(last.get(key)!==value)log(key+' · '+(last.get(key)??'new')+' → '+value);
 for(const key of last.keys())if(!current.has(key))log(key+' removed')
 }
 last=current;list.replaceChildren();
 status.textContent=info.model+' · '+new Date().toLocaleTimeString();
 for(const row of [['Type','Interface','Status or driver'],...info.rows]){
 const tr=node('tr',list);for(const cell of row)node(list.rows.length===1?'th':'td',tr,cell)
 }
 }catch(e){if(last)log(e.message);last=null;list.replaceChildren();status.textContent=e.message}finally{button.disabled=false;schedule()}
 };button.click()
 }
 node('small',area,group==='Intelligence'?(['compute','ask'].includes(op)?'LOCAL · INFERENCE':'LOCAL · COMPUTER'):'SIM · VIRTUAL CONTROL');
 node('h2',area,catalog[group][index]);node('p',area,hint);
 node('div',area).id='readings';
 if(['digital','pwm','rule','timer','app','script'].includes(op))node('div',area).id='pinboard';
 if(['rule','timer','schedule','app'].includes(op))node('div',area).id='joblist';
 if(op==='rule')builder(area);if(op==='sequence')neckStudy(area);if(op==='firmware')boards(area);
 if(op==='storage')archive(area);
 const grid=node('div',area);grid.className='fields';
 const read=fieldsIn(grid,fields);
 const actionsBar=node('div',area);actionsBar.id='actions';
 const output=node('output',area);output.id='result';
 const graph=node('canvas',area);graph.width=480;graph.height=90;
 const inspect=node('details',area);inspect.open=true;node('summary',inspect,'Device readback');const telemetry=node('pre',inspect);telemetry.id='telemetry';
 const samples=[];let waveform=[];
 function show(s){
 if(revision!==rev)return;
 renderReadings(area,op,s);
 const pins=Object.fromEntries(s.pins.map((p,i)=>[i,p]).filter(([,p])=>p.mode));
 let report;
 if(group==='Robotics'){
 const encoder=s.encoder_off?'signal lost':s.encoder;
 report={yaw:s.yaw.feedback_ticks/10,yawDrive:s.yaw.enabled,yawTarget:s.yaw.target,target:s.axis.target,angle:s.angle,ticks:s.axis.feedback_ticks,speed:s.axis.speed,drive:s.axis.enabled,stalled:s.axis.fault,blocked:s.axis.jammed,stopped:s.axis.stopped,limits:s.limits,offset:s.axis.offset,home:s.home,playing:!!s.motion,paths:Object.keys(s.paths),motor:s.duty,rpm:s.encoder_off?null:+s.rpm.toFixed(2),encoder};
 const motor=['encoder','motor'].includes(op);
 samples.push(motor?report.rpm:report.angle);if(samples.length>60)samples.shift();
 if(motor&&s.encoder_off)samples.length=0;
 plot(graph,samples,motor?-180:0,180)
 }else if(group==='GPIO'){
 report={pins,adc:s.adc,mV:s.mv,devices:s.devices,serial:s.uart.slice(-4)};
 if(op==="uart")report.stream=s.stream;
 if(op==='analog')plot(graph,s.history,0,4095);
 else if(op==='pwm')plot(graph,waveform,0,1);
 else graph.hidden=true;
 }else{
 graph.hidden=true;
 if(group==='Modules')report={devices:s.devices,installed:Object.keys(s.drivers)};
 else if(group==='Intelligence')report={profile:s.compute};
 else if(group==='System')report={power:s.power,link:s.link,rail:s.rail,boot:s.firmware,backup:s.backup,files:Object.keys(s.files),events:s.events.slice(-5)};
 else report={pins,jobs:s.jobs,files:Object.keys(s.files),recent:s.events.slice(-6)}
 }
 if(op==='firmware')area.querySelectorAll('.cpu-state').forEach((e,i)=>e.textContent=JSON.stringify(s.pair[i],null,2));
 telemetry.textContent=JSON.stringify(report,null,2);
 }
 for(const action of actions.split(' ')){
 const b=node('button',actionsBar,action);b.dataset.action=action;
 b.onclick=async()=>{
 b.disabled=true;output.textContent='Working…';output.dataset.status='busy';
 try{
 const v={op,action,...read()};
 if(op==='motor'&&action==='brake')v.duty=0;
 if(op==='i2c'&&action==='scan')v.op='devices';
 if(op==='pwm'&&action==='release')waveform=[];
 if(['open','save','delete'].includes(action)&&['script','storage'].includes(op))v.op='file';
 if(op==='compile'&&action==='run')v.op='script';
 const r=group==='Intelligence'&&op!=='compute'?await intelligence(v,area):await lab(v);
 if(rev!==revision)return;
 if(action==='open')el('#f-source').value=r.result;
 waveform=r.result?.samples||waveform;
 if(r.state)show(r.state);
 output.textContent=typeof r.result==='string'?r.result:JSON.stringify(r.result);output.dataset.status='ok'
 }catch(e){output.textContent=e.message;output.dataset.status='error'}finally{b.disabled=false}
 }
 }
 if(group==="Applications")studio(area);
 if(op==='speech'){
 const f=node('input',grid);f.type='file';f.accept='audio/*';f.id='audio';
 const check=node('label',area,'Route wake phrase to Companion');const box=node('input',check);box.type='checkbox';box.id='route';box.checked=true;
 }
 if(op==='digital'){
 const pulse=node('button',area,'Pulse UNO Q blue LED · physical');pulse.id='pulse';
 const led=node('output',area);led.id='led';
 pulse.onclick=async()=>{pulse.disabled=true;try{const r=await api('pulse');led.textContent=r.report||'LED unavailable or in use'}finally{pulse.disabled=false}}
 }
 if(op==='vision'){const label=node('label',area,'Teach this silhouette to Domino on the UNO Q · affects curiosity for up to seven days ');const box=node('input',label);box.type='checkbox';box.id='learn-shape';node('output',area).id='shape-status';const preview=node('canvas',area);preview.width=preview.height=32;preview.id='preview';preview.style='width:160px;image-rendering:pixelated';const file=node('input',grid);file.type='file';file.accept='image/*';file.id='image'}
 if(['app','storage','diagnostics'].includes(op)){
 node('small',area,'LIVE · UNO Q');const report=node('pre',area,'Reading board…');
 const refresh=()=>api(op==='app'?'apps':'diagnostics').then(s=>report.textContent=s.offline?'Board offline':s.report.trim()||'No installed apps').catch(e=>report.textContent=e.message);node('button',area,'Refresh board').onclick=refresh;refresh()
 }
 async function poll(){
 if(rev!==revision)return;
 try{show((await lab({op:'read'})).state)}catch(e){telemetry.textContent=e.message}
 if(rev===revision)setTimeout(poll,group==='Robotics'?100:450)
 }
 poll()
}
function selectPage(name){
 if(revision)stopAudio();
 ++revision;
 for(const b of nav.children)b.setAttribute('aria-pressed',String(name===b.textContent));
 desk.hidden=name!=='Companion';panel.hidden=!desk.hidden;panel.replaceChildren();
 if(!desk.hidden)return;
 const tabs=node('div',panel);tabs.id='tabs';
 node('div',panel).id='work';
 catalog[name].forEach((label,i)=>{node('button',tabs,label).onclick=()=>openTool(name,i)});
 openTool(name,0)
}
for(const name of Object.keys(catalog))node('button',nav,name).onclick=()=>selectPage(name);
for(const [i,id] of ['history','events','choices','decisions'].entries()){
 const link=node('a',el('#quick'),catalog.Companion[i]);link.href='#'+id;link.onclick=()=>{const d=el('#'+id).closest('details');if(d)d.open=true}
}
selectPage('Companion');
