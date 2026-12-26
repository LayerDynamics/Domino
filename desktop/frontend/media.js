let audioContext, playing, generation=0, capture;
function stopAudio(){
 ++generation;playing?.stop();playing=null;
 capture?.getTracks().forEach(t=>t.stop());capture=null;
 eyes.style.transform='';
}
async function speak(message){
 stopAudio();
 const n=generation;
 audioContext??=new AudioContext();
 await audioContext.resume();
 const r=await lab({op:'speech',action:'speak',message});
 const decoded=await audioContext.decodeAudioData(Uint8Array.from(r.wav).buffer);
 if(n!==generation)return 'Cancelled';
 const sound=audioContext.createBufferSource();
 sound.buffer=decoded;sound.connect(audioContext.destination);playing=sound;
 sound.onended=()=>{if(n===generation){eyes.style.transform='';playing=null}};
 sound.start();if(!reduce.matches)eyes.style.transform='translateY(-12%)';
 return r.result
}
async function hear(file){
 const n=generation;
 let ownStream;const c=new AudioContext({sampleRate:16000});
 try{
 let data;
 if(file)data=await file.arrayBuffer();
 else{
 const stream=await navigator.mediaDevices.getUserMedia({audio:true});
 ownStream=stream;capture=stream;
 if(n!==generation)throw Error('Cancelled');
 const rec=new MediaRecorder(stream),chunks=[];
 rec.ondataavailable=e=>chunks.push(e.data);
 const finished=new Promise(resolve=>rec.onstop=resolve);
 rec.start();el('#result').textContent='Recording · 4 seconds';
 await new Promise(resolve=>setTimeout(resolve,4000));
 if(rec.state!=='inactive')rec.stop();await finished;
 stream.getTracks().forEach(t=>t.stop());data=await new Blob(chunks).arrayBuffer()
 }
 if(n!==generation)throw Error('Cancelled');
 const buffer=await c.decodeAudioData(data);
 const samples=Array.from(buffer.getChannelData(0).subarray(0,96000),x=>Math.round(Math.max(-1,Math.min(x,1))*32767));
 const r=await lab({op:'speech',action:'listen',samples});
 if(n!==generation)throw Error('Cancelled');
 if(!r.awake)return 'No wake word · '+r.result;
 if(el('#route')?.checked){form.elements[0].value=r.result.replace(/[.!?]+$/,'');selectPage('Companion');form.requestSubmit()}
 return 'Wake · '+r.result;
 }finally{ownStream?.getTracks().forEach(t=>t.stop());if(capture===ownStream)capture=null;await c.close()}
}
async function intelligence(v,area){
 if(v.op==='speech'){
 if(v.action==='cancel'){stopAudio();return {result:'Stopped'}}
 return {result:v.action==='speak'?await speak(v.message):await hear(el('#audio').files[0])}
 }
 if(v.op==='ask'){
 let source=area.querySelector('#answer-source');
 if(!source){source=node('small',area);source.id='answer-source';area.querySelector('#result').after(source)}
 source.textContent='';
 if(v.action==='clear')return lab({op:'clear'});
 const reply=await lab(v);
 source.textContent=[reply.route,reply.provider,reply.grounding].filter(Boolean).join(' · ');
 return reply
 }
 const canvas=area.querySelector('#preview'),ctx=canvas.getContext('2d');
 if(v.action==='camera'){
 const n=generation,stream=await navigator.mediaDevices.getUserMedia({video:true});
 try{
 if(n!==generation)throw Error('Cancelled');
 capture=stream;const video=document.createElement('video');video.srcObject=stream;video.muted=true;
 await video.play();await new Promise(resolve=>setTimeout(resolve,250));
 if(n!==generation)throw Error('Cancelled');
 ctx.drawImage(video,0,0,32,32)
 }finally{stream.getTracks().forEach(t=>t.stop());if(capture===stream)capture=null}
 }else if(v.action==='capture'){
 ctx.fillStyle='#111';ctx.fillRect(0,0,32,32);
 ctx.fillStyle='white';ctx.fillRect(v.x-2,v.y-2,5,5)
 }else{
 const file=el('#image').files[0];if(!file)throw Error('Choose a local image');
 const image=await createImageBitmap(file);ctx.drawImage(image,0,0,32,32);image.close()
 }
 const pixels=[],data=ctx.getImageData(0,0,32,32).data;
 for(let i=0;i<data.length;i+=4)pixels.push(Math.round((data[i]*299+data[i+1]*587+data[i+2]*114)/1000));
 if(el('#learn-shape')?.checked){
 const learned=await lab({op:'learn-shape',pixels,threshold:v.threshold});
 el('#shape-status').textContent='Onboard · '+learned.result+' · silhouette '+learned.mask;
 }
 const r=await lab({op:'vision',pixels,width:32,height:32,threshold:v.threshold});
 if(r.result.center){ctx.strokeStyle='#fc8049';ctx.strokeRect(r.result.center[0]-3,r.result.center[1]-3,7,7)}
 return r
}
const notes=el('#notes');
const offline=node('label',el('#notebar').parentElement,'Work on a separate offline notebook on this computer ');
const localBook=node('input',offline);localBook.type='checkbox';localBook.id='local-book';
const syncBook=node('button',offline.parentElement,'Sync both notebooks');
const syncStatus=node('output',offline.parentElement);syncStatus.id='sync-status';
localBook.onchange=()=>{notes.replaceChildren();notebook('list')};
syncBook.onclick=()=>{if(confirm('Merge local notes with the connected device? This copies text both ways and applies deletions to both.'))notebook('sync')};
let noteVersion=0;
async function notebook(action,id,uid,message=el("#note").value){
 const version=++noteVersion;
 const local=localBook.checked||action==='sync';
 try{
 const r=await lab({op:local?'replica':'memory',action,message,id,uid});
 if(version!==noteVersion)return;
 syncStatus.textContent=action==='sync'?'Synced · '+r.count+' notes':local?'Offline copy':'Device copy';
 notes.replaceChildren();
 if(action==='sync'&&!localBook.checked){const device=await lab({op:'memory',action:'list'});if(version!==noteVersion)return;r.result=device.result}
 const matches=r.result;
 for(const item of matches){
 const row=node('div',notes,item.text+' ');
 node('button',row,'Correct').onclick=()=>{
 const revised=window.prompt('Replace this note on the selected notebook',item.text);
 if(revised!==null&&revised.trim()!==item.text)notebook('correct',item.id,item.uid,revised)
 };
 node('button',row,'Forget').onclick=()=>{if(confirm('Forget this note? '+item.text))notebook('forget',item.id,item.uid)}
 }
 if(!matches.length)notes.textContent='No notes.'
 }catch(e){if(version===noteVersion){notes.textContent=e.message;syncStatus.textContent='Operation incomplete'}}
}
for(const action of ['save','search','list'])node('button',el('#notebar'),action).onclick=()=>notebook(action);
function studio(area){
 const d=node('details',area);
 node('summary',d,'UNO Q Studio · real board applications');
 node('p',d,'Rust uses rustc with aarch64-unknown-linux-musl. C and C++ use Zig. Only compile trusted code. C++ supports the C runtime without libstdc++. Include "domino_pin.h" for the simulated pin. Python and native executables run inside the UNO Q app sandbox. Grant at most one simulated GPIO. No physical pin or network access. Names use the studio- prefix.');
 const name=node('input',d);name.value='workshop';name.id='pkg-name';name.setAttribute('aria-label','Application name');
 const rt=node('select',d);rt.id='pkg-runtime';
 for(const x of ['python','native','c','cpp','rust'])node('option',rt,x);
 const pin=node('select',d);pin.id='pkg-pin';node('option',pin,'No GPIO grant').value='';
 for(let i=0;i<16;i++)node('option',pin,'Simulated pin '+i).value=i;
 const editor=node('textarea',d);editor.id='pkg-editor';editor.rows=7;
 editor.value='from time import sleep, monotonic\nwhile True:\n    print(monotonic(), flush=True)\n    sleep(1)';
 const upload=node('input',d);upload.type='file';upload.id='pkg-bin';upload.hidden=true;
 const drafts={rust:'fn main() {\n    for tick in 0u64.. {\n        println!("Rust {tick}");\n        std::thread::sleep(std::time::Duration::from_secs(1));\n    }\n}',python:editor.value,c:'#include <stdio.h>\n#include <unistd.h>\nint main(void){for(unsigned n=0;;n++){printf("C %u\\n",n);fflush(stdout);sleep(1);}}',cpp:'#include <stdio.h>\n#include <unistd.h>\nint main(){for(auto n=0;;n++){printf("C++ %d\\n",n);fflush(stdout);sleep(1);}}'};
 let previous=rt.value;
 rt.onchange=()=>{drafts[previous]=editor.value;previous=rt.value;editor.value=drafts[previous]||'';upload.hidden=rt.value!=='native';editor.hidden=!upload.hidden};
 const buttons=node('div',d);buttons.id='manager';
 const status=node('output',d);status.id='pkg-result';
 const listing=node('pre',d);
 for(const action of ['list','build','install','start','logs','update','stop','remove']){
 const b=node('button',buttons,action);
 b.onclick=async()=>{
 if(action==='remove'&&!confirm('Remove studio-'+name.value+' and its installed executable from the UNO Q?'))return;
 status.dataset.status='busy';status.textContent='Contacting UNO Q…';
 try{
 const data={op:'package',action,name:name.value,runtime:rt.value,source:editor.value,pin:pin.value===''?null:Number(pin.value)};
 if(rt.value==='native'&&['install','update'].includes(action)){
 const file=upload.files[0];if(!file||file.size>1000000)throw Error('Choose ARM64 ELF up to 1 MB');
 data.binary=Array.from(new Uint8Array(await file.arrayBuffer()))
 }
 const r=await lab(data);
 if(action==='build'){
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob([new Uint8Array(r.image)]));a.href=url;a.download=name.value+'-arm64';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 status.textContent=r.result;status.dataset.status='ok';return}
 const apps=await lab({op:'package',action:'list',name:name.value});
 listing.textContent=apps.result||'No apps';status.textContent=r.result||listing.textContent;status.dataset.status='ok'
 }catch(e){status.textContent=e.message;status.dataset.status='error'}
 }
 }
}

for(const id of ['tint','period']){
 const f=el('#'+id),saved=localStorage.getItem('domino-'+id);
 if(saved)f.value=saved;
 f.oninput=()=>{
 localStorage.setItem('domino-'+id,f.value);
 for(const eye of document.querySelectorAll('#eyes i')){
 eye.style.background=el('#tint').value;eye.style.animationDuration=el('#period').value+'s'
 }
 };
 f.oninput();
}
