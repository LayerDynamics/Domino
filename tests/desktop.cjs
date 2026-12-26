// Run against a fresh DOMINO_LAB only. Exercise ordinary controls and rendered readback.
const {chromium}=require('playwright-core'), assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true});
 const p=await b.newPage({viewport:{width:950,height:920}});
 p.setDefaultTimeout(6000);
 const url='http://127.0.0.1:63064/';
 const delay=ms=>p.waitForTimeout(ms);
 const telemetry=async()=>JSON.parse(await p.innerText('#telemetry'));
 const wait=async test=>{
 for(let i=0;i<40;i++){const state=await telemetry();if(test(state))return state;await delay(90)}
 throw Error(String(test)+' '+JSON.stringify(await telemetry()).slice(0,500))
 };
 async function tool(group,label){
 await p.locator('nav').getByText(group,{exact:true}).click();
 await p.locator('#tabs').getByText(label,{exact:true}).click();
 await p.waitForSelector('#telemetry:has-text("{")');
 console.log(url,label,JSON.stringify(await telemetry()).slice(0,100))
 }
 async function act(action,fields={},negative=false){
 for(const [k,v] of Object.entries(fields))await p.fill('#f-'+k,String(v));
 const response=p.waitForResponse(r=>r.url().endsWith('/lab')&&JSON.parse(r.request().postData()).op!=='read');
 await p.locator('#actions [data-action="'+action+'"]').click();
 await response;
 await p.waitForFunction(()=>['ok','error'].includes(document.querySelector('#result').dataset.status));
 const message=await p.innerText('#result');
 console.log(action,message.slice(0,145));
 assert.equal(await p.getAttribute('#result','data-status'),negative?'error':'ok',message);
 return message
 }
 const r=t=>tool('Robotics',t),g=t=>tool('GPIO',t),a=t=>tool('Automation',t),m=t=>tool('Modules',t),s=t=>tool('System',t),apps=t=>tool('Applications',t);
 try{
 await p.goto(url);
 if(['share','recover-note','offline','merge','reopen'].includes(process.env.PHASE)){await require('./notebook.cjs')(p,process.env.PHASE);return}
 if(process.env.PHASE==='pair'){await require('./pair.cjs')(p,tool);return}
 if(process.env.PHASE==='handoff'){await require('./compute.cjs')(p,tool);return}
 if(process.env.PHASE==='recall'){await require('./recall.cjs')(p,tool);return}
 if(process.env.PHASE==='inventory'){
 for(const [category,label] of [['GPIO','Digital I/O'],['System','Power']]){
 await p.locator('nav').getByText(category,{exact:true}).click();
 await p.locator('#tabs').getByText(label,{exact:true}).click();
 const linux=p.locator('#linux');await linux.getByRole('button').click();await linux.locator('button:enabled').waitFor();
 const result=await linux.innerText();assert.match(result,/gpiochip1/);
 assert.match(result,category==='GPIO'?/gpiochip1\/0/:/cpuss0-thermal/);
 console.log(label,result.slice(0,460))
 }

 await p.locator('nav').getByText('Modules',{exact:true}).click();
 for(const tab of ['Connected Devices','Installed Drivers']){
 await p.locator('#tabs').getByText(tab,{exact:true}).click();
 const panel=p.locator('#inventory'),refresh=panel.getByRole('button');
 const read=async()=>{
 await panel.locator('button:enabled').waitFor();
 const report=await panel.innerText();console.log(tab,report);
 assert.match(report,/Arduino UnoQ/);assert.match(report,/spidev0.0/);
 assert.match(report,/Reserved address/);assert.match(report,/anx7625/);
 };
 await read();
 await p.route('**/inventory',route=>route.fulfill({json:{offline:true}}),{times:1});
 await refresh.click();await panel.locator('p').filter({hasText:/Board offline/}).waitFor();
 assert.equal(await panel.locator('tr').count(),0);console.log('offline response removed stale data');
 await refresh.click();await read();
 if(tab==="Connected Devices"){
 const reply=p.waitForResponse(r=>r.url().endsWith("/inventory"));await p.check("#watch-devices");
 const snapshot=await (await reply).json();assert.equal(snapshot.model,"Arduino UnoQ");await p.uncheck("#watch-devices");console.log("Watch refreshed",snapshot.rows.length);
 }
 }
 return
 }
 if(process.env.PHASE==='serial'){
 await g('Analog Monitor');await act('sample',{mv:1650});
 await g('UART Terminal');await act('stream',{baud:9600},true);
 await act('stream',{baud:115200,period_ms:100});
 await act('stream',{},true);await delay(360);
 await g('Analog Monitor');await act('sample',{mv:350});
 await g('UART Terminal');await delay(340);
 const data=JSON.parse(await act('drain')).frames;
 assert(data.some(f=>f.rx==='ADC 2048'));assert.equal(data.at(-1).rx,'ADC 434');
 await delay(2200);await act('stop');
 const full=JSON.parse(await act('drain'));assert.equal(full.frames.length,16);assert(full.dropped>0);
 assert(full.frames.every((f,i,a)=>!i||f.ms>a[i-1].ms));
 await delay(260);assert.deepEqual(JSON.parse(await act('drain')).frames,[]);
 console.log('Overflow',full.dropped,'ADC change and stop verified');return
 }
 if(process.env.PHASE==='signals'){
 await g('Digital I/O');await act('capture',{pin:2},true);
 for(const duty of [25,75,0]){
 await g('PWM Generator');await act('generate',{pin:4,hz:1000,duty});
 await g('Digital I/O');
 if(duty===25)await act('wire',{source:4,pin:2});
 if(duty===75){
 await act('stuck-low');await act('capture',{},true);assert.equal((await telemetry()).pins[2].value,0);await act('repair');
 }
 const result=await act('capture',{pin:2},!duty);
 if(duty){const v=JSON.parse(result);assert.equal(v.measured_hz,1000);assert.equal(v.measured_duty,duty);assert.equal(v.cycles,4)}
 }
 await act('release');await g('PWM Generator');await act('release',{pin:4});
 await r('Motor Controller');await act('drive',{duty:45});await wait(t=>t.rpm>35);
 await act('brake');await wait(t=>Math.abs(t.rpm)<0.05);
 await r('Encoder Monitor');assert.notEqual((await telemetry()).encoder,0);
 await act('zero');assert.equal(JSON.parse(await act('sample')).ticks,0);
 await a('Rules');
 for(const pin of [6,7])await act('save',{name:'fan'+pin,event:'bell',source:'toggle '+pin});
 await a('Events');await act('publish',{name:'bell'});
 const fired=t=>[6,7].every(pin=>t.jobs['rule/fan'+pin].runs===1&&t.pins[pin].value===1);
 await wait(fired);await act('publish',{name:'silence'});assert(fired(await telemetry()));
 await act('publish',{name:'bell'});await wait(t=>[6,7].every(pin=>t.jobs['rule/fan'+pin].runs===2&&t.pins[pin].value===0));
 console.log('Both subscribers changed twice with unmatched event between');
 await a('Timers');await act('save',{name:'cycle',ms:700,source:'toggle 5'});await wait(t=>t.jobs['timer/cycle'].runs>=2);
 await act('stop');const held=await telemetry();await delay(1750);const still=await telemetry();
 assert.equal(still.jobs['timer/cycle'].runs,held.jobs['timer/cycle'].runs);assert.equal(still.pins[5].value,held.pins[5].value);
 await act('start');await wait(t=>t.pins[5].value!==held.pins[5].value);console.log('Stopped count held then pin toggled on resume',held.jobs['timer/cycle'].runs);return
 }
 if(process.env.PHASE==='edges'){
 await a('Timers');const t=await telemetry();
 const moved=await wait(s=>s.jobs['timer/cycle'].runs>t.jobs['timer/cycle'].runs&&s.pins[5].value!==t.pins[5].value);
 console.log('Post restart',t.pins[5].value,moved.pins[5].value,t.jobs['timer/cycle'].runs,moved.jobs['timer/cycle'].runs);
 await act('stop',{name:'cycle'});return
 }
 if(process.env.PHASE==='motor'){
 const panel=()=>r('Motor Controller');
 await panel();
 const drive=async duty=>{
 const samples=[],start=performance.now(),goal=duty*1.8;
 await act(duty?'drive':'brake',duty?{duty}:{});
 const settled=await wait(t=>{
 if(t.motor!==duty)return false;
 if(samples.at(-1)?.[1]!==t.rpm)samples.push([Math.round(performance.now()-start),t.rpm,t.encoder]);
 return Math.abs(t.rpm-goal)<0.15
 });
 console.log('ms, RPM, counts',samples);
 assert.ok(samples.length>=2);
 for(let i=1;i<samples.length;i++)assert.ok(Math.abs(samples[i][1]-goal)<Math.abs(samples[i-1][1]-goal));
 await delay(900);
 const later=await telemetry();
 assert.equal(later.motor,duty);
 assert.ok(Math.abs(later.rpm-goal)<0.15);
 console.log('settled counts',settled.encoder,later.encoder);
 if(duty)assert.equal(Math.sign(later.encoder-settled.encoder),Math.sign(duty));
 else assert.ok(Math.abs(later.encoder-settled.encoder)<=1)
 };
 await drive(45);await drive(-60);await drive(0);
 await act('drive',{duty:50});await wait(t=>t.rpm>75);
 await s('Power');await act('off');await wait(t=>t.power===false);
 await panel();const off=await wait(t=>t.motor===0&&t.rpm===0);
 await act('drive',{duty:50},true);
 await s('Power');await act('on');await wait(t=>t.power===true);
 await panel();await delay(900);const restored=await telemetry();
 console.log('off and restored counts, duty, RPM',off.encoder,restored.encoder,restored.motor,restored.rpm);
 assert.deepEqual([restored.encoder,restored.motor,restored.rpm],[off.encoder,0,0]);
 await drive(30);await drive(0);return
 }
 if(process.env.PHASE==='servo'){
 await r('Calibration');
 await act('apply',{min:10,max:165,home:90,offset:5});
 await wait(t=>t.ticks===950);
 await r('Servo Controller');
 const travel=async(from,angle,speed)=>{
 const start=performance.now(),samples=[],direction=Math.sign(angle-from);
 await act('move',{angle,speed});
 const end=await wait(t=>{
 if(t.target!==angle)return false;
 assert.equal(t.speed,speed);
 const last=samples.at(-1)?.[1]??(from+5)*10;
 assert.ok((t.ticks-last)*direction>=0);
 assert.ok((t.ticks-(angle+5)*10)*direction<=0);
 if(t.ticks!==last)samples.push([Math.round(performance.now()-start),t.ticks]);
 return t.ticks===(angle+5)*10
 });
 console.log({angle,speed,samples});
 assert.ok(samples.length>=3);assert.equal(end.angle,angle);
 await delay(450);assert.equal((await telemetry()).ticks,end.ticks);
 return samples.at(-1)[0]
 };
 const slow=await travel(90,150,20);
 for(const fields of [{angle:9},{angle:166},{angle:90,speed:0}])await act('move',fields,true);
 assert.equal((await telemetry()).ticks,1550);
 await act('jam');await act('move',{angle:90,speed:40});
 console.log('Stall',await wait(t=>t.stalled&&!t.drive&&t.ticks===1550));
 await act('reset',{},true);await act('release');await act('reset');
 await wait(t=>!t.stalled&&!t.blocked&&!t.drive);
 const fast=await travel(150,90,40);
 assert.ok(slow>fast*1.4);return
 }
 if(process.env.PHASE==='gaze'){
 const speech=[];
 p.on('request',r=>{if(r.url().endsWith('/lab')&&JSON.parse(r.postData()).op==='speech')speech.push(r.url())});
 await p.locator('#quick').getByText('Expressions',{exact:true}).click();
 await p.locator('#gaze-details summary').click();
 await p.evaluate(()=>{
 const eyes=document.querySelector('#eyes'),face=document.querySelector('section');
 window.framesSeen=[];
 function capture(){
 const y=new DOMMatrix(getComputedStyle(eyes).transform==='none'?'':getComputedStyle(eyes).transform).f;
 const rot=new DOMMatrix(getComputedStyle(face).transform==='none'?'':getComputedStyle(face).transform).b;
 window.framesSeen.push([performance.now(),y,rot]);requestAnimationFrame(capture)
 }
 capture()
 });
 const frames=async(tilt)=>{
 await p.waitForTimeout(500);
 const rows=await p.evaluate(()=>window.framesSeen.splice(0));
 const eye=rows.find(r=>r[1]<-0.1),pose=rows.find(r=>Math.abs(r[2])>0.001);
 console.log('Rendered eyes, pose, final',eye,pose,rows.at(-1),await p.innerText('p[role=status]'));
 assert.ok(eye);
 if(tilt)assert.ok(pose&&pose[0]>eye[0]);else assert.equal(pose,undefined);
 assert.deepEqual(rows.at(-1).slice(1),[0,0])
 };
 const send=async()=>{
 await p.fill('form input','Domino, look at me');
 await p.click('form button');
 await p.waitForSelector('#retry-gaze:enabled',{timeout:35000});
 const t=JSON.parse(await p.innerText('#gaze-log'));console.log(url,t);return t
 };
 const t=await send(),events=t.events;await frames(true);
 assert(t.samples.some(([ms,ticks])=>ms>events[3].ms&&ms<events[4].ms&&ticks>events[0].ticks&&ticks<events[4].ticks));
 assert(t.samples.some(([ms,ticks])=>ms>events[5].ms&&ticks>events[0].ticks&&ticks<events[4].ticks));
 assert.deepEqual(events.map(e=>e.event),['received','accepted','eyes_started','tilt_started','settled','returning','idle']);
 assert(events[3].ms-events[2].ms>=150);assert(events[5].ms-events[4].ms>=700);
 assert.equal(events[4].ticks-events[0].ticks,120);assert.equal(events[6].ticks,events[0].ticks);
 await p.click('#retry-gaze');await p.waitForSelector('p:has-text("Duplicate")');console.log('duplicate',await p.innerText('p[role=status]'));
 await p.uncheck('#virtual-neck');const disabled=await send();assert.notEqual(disabled.id,t.id);await frames(false);
 await p.click("#retry-gaze");await p.waitForSelector('p:has-text("Duplicate")');
 assert.deepEqual(JSON.parse(await p.innerText("#gaze-log")),disabled);
 assert.deepEqual(disabled.events.map(e=>e.event),['received','accepted','eyes_started','unavailable','idle']);
 assert.equal(speech.length,0);console.log('Speech requests',speech.length);return
 }
 if(process.env.PHASE==='activity-live')return await require('./activity-live.cjs')(b,p);
 if(process.env.PHASE==='activity'){
 const read=async()=>{
 await p.locator('aside').waitFor();
 await p.locator('#quick').getByText('Activity',{exact:true}).click();
 await p.waitForSelector('#decisions li',{timeout:35000});
 const count=Number((await p.innerText('#idle')).match(/Idle · ([0-9]+)/)[1]);
 const decisions=await p.locator('#decisions li').allTextContents();
 assert(decisions.length<=6);assert.match(decisions[0],/energy .*% → .*%/);
 console.log(url,'Activity',count,decisions);
 return {count,decisions}
 };
 const first=await read();
 if(process.env.PREVIOUS_IDLE)assert(first.count>Number(process.env.PREVIOUS_IDLE));
 await p.reload();const next=await read();
 assert(next.decisions.includes(first.decisions[0]));
 await p.getByText('How I choose an idle expression').click();
 const rows=await p.locator('#probabilities tr').allTextContents();
 assert.equal(rows.length,3);
 console.log('Personality',rows);
 await p.locator('#quick').getByText('Memories',{exact:true}).click();
 assert(await p.isVisible('#events'));return
 }
 if(process.env.PHASE==='neck'){
 await r('Motion Sequences');
 await act('save',{name:'nod',points:'100/181,90/90'},true);
 await act('save',{points:'110/70,80/100,94/86',ms:950});
 const pathRun=async()=>{
 await act('replay');
 const samples=[];let stage=0;
 for(let i=0;i<70;i++){
 const t=await telemetry(),v=[t.angle,t.yaw,t.playing];
 if(JSON.stringify(samples.at(-1))!==JSON.stringify(v))samples.push(v);
 if(t.playing&&stage===0&&t.angle>103&&t.yaw<77)stage=1;
 if(t.playing&&stage===1&&t.angle<86&&t.yaw>94)stage=2;
 if(!t.playing&&samples.some(x=>x[2])){
 console.log('Pitch, yaw, playing',samples);
 assert.equal(stage,2);assert.deepEqual(v,[94,86,false]);assert.equal(t.stalled,false);
 return v
 }
 await delay(90)
 }
 throw Error('Playback timeout '+JSON.stringify(samples))
 };
 const first=await pathRun();
 await act('jam-yaw');await act('replay');
 console.log('stall',await wait(t=>t.stalled&&!t.yawDrive&&!t.drive&&!t.playing));
 await act('release-yaw');await r('Servo Controller');await act('reset');
 await r('Motion Sequences');await act('replay',{name:'nod'});
 await wait(t=>t.yaw<85);await act('cancel');
 const held=await wait(t=>!t.yawDrive&&!t.drive&&!t.playing);await delay(600);
 assert.equal((await telemetry()).yaw,held.yaw);assert.equal((await telemetry()).angle,held.angle);
 console.log('cancel held',held.angle,held.yaw);
 await delay(2800);const stopped=await telemetry();
 assert.deepEqual([stopped.angle,stopped.yaw,stopped.playing],[held.angle,held.yaw,false]);
 assert.deepEqual(await pathRun(),first);return
 }
 if(process.env.PHASE==='supply'){
 await s('Power');await act('load',{load_ma:1200});
 const trip=await wait(t=>!t.power&&t.rail.trip_ma>=1200);
 console.log('cutoff',trip.rail);assert.equal(trip.rail.estimated_mV,0);
 await act('on',{},true);await act('reset',{},true);
 await act('load',{load_ma:0});await act('reset');await act('on');
 console.log('restored',(await wait(t=>t.power&&t.rail.trip_ma===null)).rail);return
 }
 if(process.env.PHASE==='restart'){
 await g('I²C Devices');assert.equal(await act('read'),'E4 0C');
 await apps('Scripts');await act('open');assert.equal(await p.inputValue('#f-source'),'pin 12 1');
 await a('Timers');assert((await telemetry()).jobs['timer/pulse'].runs>=2);
 await r('Servo Controller');assert.equal((await telemetry()).drive,false);return;
 }
 if(process.env.PHASE==="recovery"){await require("./recovery.cjs")(p,tool);return}
 if(process.env.PHASE==="board"){await require("./board-apps.cjs")(p,tool);return}
 if(process.env.PHASE==='media'){await require('./media.cjs')(p,tool);return}
 await r('Servo Controller');
 assert.equal((await telemetry()).angle,90);
 await act('move');console.log('intermediate',await wait(t=>t.angle>90&&t.angle<120&&t.target===120));
 await wait(t=>t.ticks===1200);await act('move',{angle:181},true);await act('jam');await act('move',{angle:90});
 await wait(t=>t.stalled&&!t.drive&&t.ticks===1200);await act('reset',{},true);await act('release');await act('reset');await act('move');await wait(t=>t.angle===90);
 await act('move',{angle:120,speed:1});await act('stop');await act('move',{},true);await act('reset');await act('move',{angle:90,speed:30});await wait(t=>t.angle===90);
 await r('Calibration');await act('apply',{min:120},true);await act('apply',{min:10});await wait(t=>t.ticks===950);
 await r('Motion Sequences');await act('save',{ms:400});await act('replay');await wait(t=>t.angle>95);await wait(t=>t.angle<82&&t.playing);await wait(t=>t.angle===90&&!t.playing);
 await r('Motor Controller');await act('drive');await wait(t=>t.rpm>50);await act('drive',{duty:-60});await wait(t=>t.rpm< -50);
 await r('Encoder Monitor');const ticks=(await telemetry()).encoder;await wait(t=>t.encoder<ticks);await act('disconnect');assert.equal((await telemetry()).motor,0);await act('sample',{},true);await act('reconnect');
 await r('Motor Controller');await act('brake');await wait(t=>Math.abs(t.rpm)<0.2);
 await g('Digital I/O');await act('output',{pin:3});await act('wire',{pin:2});await wait(t=>t.pins[2].value===1);await act('output',{pin:3,value:0});await wait(t=>t.pins[2].value===0);
 await g('PWM Generator');await act('generate',{pin:3},true);
 const wave=JSON.parse(await act('generate',{pin:4}));assert.equal(wave.samples.reduce((a,b)=>a+b),10);
 await a('Rules');await act('save',{name:'wire',event:'pin2_1',source:'pin 13 1'});await act('save',{name:'lamp',event:'high',source:'pin 3 1'});
 await g('Digital I/O');await act('input',{pin:2,value:1},true);
 await g('Analog Monitor');await act('sample',{mv:4000},true);assert.equal(JSON.parse(await act('sample',{mv:1650})).counts,2048);await wait(t=>t.pins[2].value===1&&t.pins[13]?.value===1);
 await a('Events');await act('publish');await wait(t=>t.jobs['rule/lamp'].runs===2);
 await m('Configuration');await act('enable');
 await g('I²C Devices');assert.equal(await act('read'),'E4 0C');
 await m('Connected Devices');await act('attach');await act('attach',{},true);
 await g('I²C Devices');await act('write',{address:32});assert.equal(await act('read'),'AB CD');
 await m('Installed Drivers');await act('remove',{},true);
 await m('Connected Devices');await act('detach');
 await g('I²C Devices');await act('read',{address:32},true);
 await m('Installed Drivers');await act('remove');await act('install');
 await g('SPI Devices');await act('write');await act('read',{mode:1},true);assert.equal(await act('read',{mode:0}),'A4 1B');
 await g('UART Terminal');await act('send',{baud:9600},true);assert.equal(JSON.parse(await act('send',{baud:115200})).rx,'ADC 2048');
 await a('Timers');await act('save',{source:'toggle 5',ms:350});await wait(t=>t.jobs['timer/pulse'].runs>=2);await act('stop');
 await a('Scheduled Tasks');const due=new Date(Date.now()+2400);await act('save',{at:new Date(due-due.getTimezoneOffset()*60000).toISOString().slice(0,19)});
 await act('stop');await act('start');assert.equal((await telemetry()).jobs['schedule/alarm'].runs,0);
 await wait(t=>t.pins[7]?.value===1&&t.jobs['schedule/alarm'].runs===1);
 await act('start',{},true);await apps('Installed Apps');
 for(const [name,pin] of [['one',8],['two',9]]){await act('install',{name,source:'toggle '+pin,ms:300});await act('start')}
 const first=(await wait(t=>t.jobs['app/two'].runs>=2)).jobs['app/one'].runs;
 await act('update',{source:'pin 8 0'},true);await act('update',{source:'pin 4 0'},true);assert.equal((await telemetry()).jobs['app/two'].source,'toggle 9');
 const n=(await telemetry()).jobs['app/two'].runs;await act('update',{source:'pin 9 1'});await wait(t=>t.jobs['app/two'].runs>=n+2&&t.pins[9]?.value===1);
 await act('stop');await act('remove');await wait(t=>!t.jobs['app/two']&&t.jobs['app/one'].runs>first+2);
 await act('stop',{name:'one'});
 await apps('Scripts');await act('save',{source:'pin 12 1'});await act('run');await wait(t=>t.pins[12].value===1);
 await apps('Developer Tools');await act('compile',{source:'unknown'},true);assert.match(await act('compile',{source:'toggle 5'}),/Toggle/);
 await s('Storage');await act('open');assert.equal(await p.inputValue('#f-source'),'pin 12 1');
 await s('Connectivity');await act('disconnect');await wait(t=>!t.link);await act('connect');
 await s('Firmware');await act('backup');await act('flash');await wait(t=>t.boot[1].includes('pin 8'));await act('flash',{source:'unknown'},true);await act('restore');await wait(t=>t.boot[1]==='log user-ready');await g('Digital I/O');assert(!(await telemetry()).pins[8]);
 await s('Power');await act('off');await wait(t=>t.rail.estimated_mA===0);await act('on');await wait(t=>t.rail.estimated_mA>0);
 await s('Diagnostics');assert(JSON.parse(await act('inspect')).limits_ok);
 }finally{await b.close()}
})()
