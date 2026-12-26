function renderReadings(area,op,s){
 if(op==='driver'&&!area.querySelector('#native-drivers'))nativeDrivers(area);
 const readings=area.querySelector('#readings');
 const labels={
 servo:[['Position',s.angle+'°'],['Target',s.axis.target+'°'],['Drive',s.axis.fault?'Stalled':s.axis.enabled?'Active':'Disarmed']],
 motor:[['Drive',s.duty+'%'],['Speed',s.encoder_off?'Lost':s.rpm.toFixed(1)+' rpm']],
 sequence:[['Pitch / yaw',s.angle+'° / '+s.yaw.feedback_ticks/10+'°'],['Path',s.motion?'Running':'Idle'],['Saved',Object.keys(s.paths).length]],
 encoder:[['Ticks',s.encoder??'Lost'],['Speed',s.encoder_off?'Lost':s.rpm.toFixed(1)+' rpm']],
 calibrate:[['Offset',s.axis.offset+'°'],['Home',s.home+'°'],['Limits',s.limits.join('–')+'°']],
 analog:[['Voltage',(s.mv/1000).toFixed(3)+' V'],['Counts',s.adc],['Samples',s.history.length]],
 power:[['Virtual rail',s.rail.estimated_mV+' mV'],['Estimated',s.rail.estimated_mA+' mA']],
 storage:[['Files',Object.keys(s.files).length],['Jobs',Object.keys(s.jobs).length],['Notes',s.notes.length]],
 diagnostics:[['Faults',Object.values(s.jobs).filter(j=>j.error).length+Number(s.axis.fault)+Number(s.encoder_off)],['Link',s.link?'Up':'Down'],['Power',s.power?'On':'Off']]
 };
 const measures=labels[op]||[['Power',s.power?'On':'Off'],['Virtual link',s.link?'Up':'Down'],['Running',Object.values(s.jobs).filter(j=>j.running).length]];
 const items=measures.map(([k,v])=>{const card=document.createElement('div');node('small',card,k);node('strong',card,v);return card});
 readings.replaceChildren(...items);
 const pinboard=area.querySelector('#pinboard');
 if(pinboard)pinboard.replaceChildren(...s.pins.map((pin,i)=>{
 const card=document.createElement('div');card.className=pin.mode?'used':'';
 node('small',card,'D'+i);node('strong',card,pin.mode==='pwm'?pin.duty+'%':pin.mode?pin.value:'–');
 card.title=pin.mode||'Unassigned';return card
 }));
 const table=area.querySelector('#joblist');
 if(table){
 const entries=Object.entries(s.jobs).filter(([key])=>key.startsWith(op+'/'));
 table.replaceChildren(...entries.map(([key,j])=>{
 const row=document.createElement('div');
 const btn=node('button',row,key.split('/')[1]);
 btn.onclick=()=>{
 el('#f-name').value=key.split('/')[1];el('#f-source').value=j.source;
 if(el('#f-event'))el('#f-event').value=j.event;
 if(el('#f-ms'))el('#f-ms').value=j.interval;
 if(el('#f-at'))el('#f-at').value=new Date(j.due-new Date(j.due).getTimezoneOffset()*60000).toISOString().slice(0,19)
 };
 node('span',row,(j.error|| (j.running?'Active':'Stopped'))+' · '+j.runs+' runs');
 return row;
 }))
 }
}
function builder(area){
 const editor=node('details',area);editor.id='builder';
 node('summary',editor,'Build a rule without code');
 const row=node('div',editor);row.className='fields';
 const read=fieldsIn(row,{when:['high','low','light','pin2_1','pin2_0'],then:['pin','toggle','servo','motor'],channel:6,level:1});
 node('button',editor,'Use this rule').onclick=()=>{
 const v=read();
 el('#f-event').value=v.when;
 el('#f-source').value=v.then==='pin'?'pin '+v.channel+' '+v.level:v.then==='toggle'?'toggle '+v.channel:v.then+' '+v.level;
 };
 node('p',editor,'High and low use ADC0 at 1650 mV. Light uses the vision detector. Select Save to activate.');
}
function archive(area){
 const d=node('details',area);node('summary',d,'Command file backup and recovery');
 node('p',d,'Downloads local command files. Restoring replaces only those files. It never starts a job.');
 const f=node('input',d);f.type='file';f.accept='.json';f.id='archiveFile';
 const msg=node('output',d);
 for(const a of ['Export files','Restore files']){
 node('button',d,a).onclick=async()=>{
 try{
 if(a.startsWith('Export')){
 const files=(await lab({op:'read'})).state.files;
 const blob=new Blob([JSON.stringify({format:1,files},null,2)],{type:'application/json'});
 const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='domino-commands.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
 msg.textContent=Object.keys(files).length+' files exported'
 }else{
 if(!f.files.length||f.files[0].size>48000)throw Error('Choose a backup up to 48 KB');
 const archive=JSON.parse(await f.files[0].text());
 if(!confirm('Replace all command files with the selected backup?'))return;
 const result=await lab({op:'restore-files',archive});msg.textContent=result.result+' files restored'
 }
 }catch(e){msg.textContent=e.message}
 }
 }
}

function neckStudy(area){
 headPath(area);
 const box=node('details',area);
 node('summary',box,'Neck geometry and load');
 node('p',box,'Side view only. Two 68 mm links. Height is head center above desk. Positive COM is forward. Gravity excludes links, cables and acceleration. Pitch screen uses 0.104 N·m and a 2× reserve. No motion.');
 const grid=node('div',box);grid.className='fields';
 const read=fieldsIn(grid,{forward_mm:0,height_mm:131,pitch_deg:0,mass_g:450,com_mm:10});
 neckSweep(box,read);
 const button=node('button',box,'Evaluate pose'),out=node('output',box);out.id='neck-report';
 button.onclick=async()=>{
 out.textContent='Calculating…';
 try{
 const {result:r}=await lab({op:'neck',...read()});
 const show=(values,n)=>values.map(v=>v.toFixed(n)).join(' / ');
 out.textContent='Base / elbow / wrist · '+show(r.joints_deg,1)+'° · '+show(r.gravity_Nm,4)+' N·m · Head bottom '+r.head_bottom_mm.toFixed(1)+' mm · Pitch '+(r.pitch_2x_within_estimate?'within estimate':'exceeds estimate')+' · One XL330 stall scenario '+r.one_axis_stall_W.toFixed(2)+' W';
 }catch(e){out.textContent=e.message}
 }
}

function neckSweep(box,read){
 const d=node('details',box);node('summary',d,'Path, actuator and supply comparison');
 node('p',d,'Screen a straight move from Idle to the pose above or the complete Sleep → Idle → Attend → Stretch → Idle → Sleep cycle. Assumptions below are editable. Mass per link is in grams. Each joint uses estimated working torque in N·m and peak current in A. Shared 5 V loop, 150 mV drop budget. No cable mass, dynamics or 3D collision check.');
 const g=node('div',d);g.className='fields';
 const params=fieldsIn(g,{link_g:0,base_nm:0.104,base_a:1.47,elbow_nm:0.104,elbow_a:1.47,wrist_nm:0.104,wrist_a:1.47,loop_mohm:50,rail_a:3});
 const single=node('button',d,'Sweep to pose'),all=node('button',d,'Sweep cycle');
 const report=node('output',d);report.id='sweep-report';report.style.whiteSpace='pre-line';
 const canvas=node('canvas',d);canvas.width=420;canvas.height=340;canvas.hidden=true;
 const slider=node('input',d);slider.type='range';slider.min=0;slider.hidden=true;slider.setAttribute('aria-label','Inspect path frame');
 async function run(cycle){
 single.disabled=all.disabled=true;canvas.hidden=slider.hidden=true;
 try{
 const {result:r}=await lab({op:'sweep',...read(),...params(),cycle});
 const power=r.supply,show=x=>x.toFixed(3);
 report.textContent=[r.samples+' poses · top '+r.max_height_mm.toFixed(1)+' mm',
 ...power.axes.map((j,i)=>j.joint+' · '+r.min_deg[i].toFixed(1)+'° to '+r.max_deg[i].toFixed(1)+'° · needs '+show(j.required_nm)+' N·m at 2× · '+(j.within_estimate?'within estimate':'short by '+show(-j.margin_nm))),
 'Simultaneous peak '+power.simultaneous_a.toFixed(2)+' A · '+power.input_w.toFixed(2)+' W · '+(power.within_current_budget?'within current budget':'over current budget'),
 'Loop drop '+(1000*power.drop_v).toFixed(1)+' mV · '+(power.within_drop_budget?'within drop budget':'over drop budget')+' · maximum '+power.max_loop_mohm.toFixed(1)+' mΩ'].join('\n');
 canvas.hidden=slider.hidden=false;slider.max=r.frames.length-1;slider.value=0;
 const ctx=canvas.getContext('2d');
 slider.oninput=()=>{
 const [ex,ez,x,z,a]=r.frames[+slider.value];ctx.resetTransform();ctx.fillStyle='#102532';ctx.fillRect(0,0,420,340);ctx.translate(210,326);ctx.scale(1,-1);
 ctx.fillStyle='#53626b';ctx.fillRect(-63,0,126,96);ctx.clearRect(-46,82,92,14);
 ctx.fillStyle='#f2ac67';for(const f of r.frames)ctx.fillRect(f[2]-1,f[3]-1,2,2);
 ctx.beginPath();ctx.moveTo(0,60);ctx.lineTo(ex,ez);ctx.lineTo(x,z);ctx.strokeStyle='#96ffda';ctx.lineWidth=5;ctx.stroke();
 ctx.translate(x,z);ctx.rotate(a*Math.PI/180);ctx.strokeStyle='#fff6d0';ctx.lineWidth=2;ctx.strokeRect(-43,-47,86,94);
 };slider.oninput()
 }catch(e){report.textContent=e.message}finally{single.disabled=all.disabled=false}
 }
 single.onclick=()=>run(false);all.onclick=()=>run(true)
}

function boards(area){
 const panel=node('details',area);panel.id='rv32';node('summary',panel,'Independent virtual controllers · RV32I');
 node('p',panel,'Raw little-endian RV32I, 2 KiB per target. Each processor has private RAM, clock, GPIO and a separate backup. These controls only program the simulator.');
 for(const target of [0,1]){
 const id=target?'B':'A',group=node('fieldset',panel);group.id='cpu-'+id;
 node('legend',group,'Controller '+id);const data=node('pre',group);data.className='cpu-state';
 const file=node('input',group);file.type='file';file.setAttribute('aria-label','Image '+id);
 const status=node('output',group);
 for(const action of ['flash','backup','download','hold','reset','erase','restore']){
 const b=node('button',group,action);
 b.onclick=async()=>{
 if(['flash','erase','restore'].includes(action)&&!confirm('Replace the virtual firmware of '+id+'?'))return;
 status.textContent='Working…';status.dataset.status='busy';
 try{
 const v={op:'cpu',target,action};
 if(action==='flash'){
 const f=file.files[0];if(!f||f.size>2048)throw Error('Select an image up to 2048 bytes');
 v.bytes=Array.from(new Uint8Array(await f.arrayBuffer()))
 }
 const r=await lab(v);
 if(action==='download'){
 const url=URL.createObjectURL(new Blob([new Uint8Array(r.result)]));
 const a=document.createElement('a');a.href=url;a.download='domino-'+id+'.bin';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 data.textContent=JSON.stringify(r.state.pair[target],null,2);status.textContent=action+' · '+id;status.dataset.status='ok'
 }catch(e){status.textContent=e.message;status.dataset.status='error'}
 }
 }
 }
}

function headPath(area){
 const box=node('details',area);
 node('summary',box,'R5 · Guided lift and head rotation');
 node('p',box,'Preview only · no motor output. Drop 0–38 mm. Pitch ±9°, roll ±7°, combined absolute tilt ≤10°, yaw ±18°. Rotation requires zero drop.');
 const read=['start','end'].map((prefix,i)=>{
  node('h4',box,i?'Destination':'Starting pose');
  const grid=node('div',box);grid.className='fields';
  const keys=['drop','pitch','roll','yaw'].map(k=>prefix+'_'+k);
  const values=i?[38,0,0,0]:[0,6,-4,18];
  const fields=fieldsIn(grid,Object.fromEntries(keys.map((k,j)=>[k,values[j]])));
  for(const field of grid.querySelectorAll('input'))field.step='any';
  return ()=>Object.values(fields());
 });
 const run=node('button',box,'Preview R5 motion');
 const report=node('output',box);report.id='r5-report';
 const slider=node('input',box);slider.type='range';slider.hidden=true;slider.min=0;
 slider.setAttribute('aria-label','Inspect R5 motion');
 let revision=0;
 box.addEventListener('input',e=>{
  if(e.target!==slider){revision++;slider.hidden=true;report.textContent='';}
 });
 run.onclick=async()=>{
  const rev=++revision;run.disabled=true;slider.hidden=true;report.textContent='';
  try{
   const path=read.flatMap(f=>f());
   const {result:frames}=await lab({op:'head-path',path});
   if(rev!==revision)return;
   const all=[path.slice(0,4),...frames];
   slider.max=frames.length;slider.value=frames.length;slider.hidden=false;
   slider.oninput=()=>{
    const i=Number(slider.value),[d,p,r,y]=all[i].map(n=>Number(n.toFixed(3)));
    report.textContent=i*20+' / '+frames.length*20+' ms · drop '+d+' mm · pitch '+p+'° · roll '+r+'° · yaw '+y+'°';
   };slider.oninput();
  }catch(e){if(rev===revision)report.textContent=e.message}
  finally{run.disabled=false}
 };
}

function nativeDrivers(area){
 const section=document.createElement('section');section.id='native-drivers';area.prepend(section);
 node('small',section,'LIVE · UNO Q');
 node('h2',section,'Native sensor decoders');
 node('p',section,'Install trusted programs on the board with domino-driver. Read runs the selected decoder under your board account.');
 const refresh=node('button',section,'List decoders'),entries=node('div',section),status=node('output',section);
 let sequence=0;
 refresh.onclick=async()=>{
  const id=++sequence;entries.replaceChildren();status.textContent='Reading registry…';
  try{
   const {result}=await lab({op:'native-decoder',name:''});
   if(id!==sequence)return;
   status.textContent=result?'':'No installed decoders';
   if(!result)return;
   for(const line of result.split('\n')){
    const row=node('p',entries,line+' ');
    const [name,zone,gain,state]=line.split(' ');
    if(state!=='on')continue;
    const read=node('button',row,'Read '+name);
    read.onclick=async()=>{
     const query=++sequence;status.textContent='Sampling…';
     try{
      const r=await lab({op:'native-decoder',name});
      if(query===sequence)status.textContent=r.result;
     }catch(e){if(query===sequence)status.textContent=e.message}
    };
   }
  }catch(e){if(id===sequence)status.textContent=e.message}
 };
 refresh.click();
}
