// Explicit opt-in: creates and removes only this run's unique test packages.
const assert=require('node:assert/strict');
module.exports=async(p,tool)=>{
 assert(process.env.ANDROID_SERIAL?.trim(), 'Set ANDROID_SERIAL');
 assert.equal(process.env.DOMINO_BOARD_TEST,process.env.ANDROID_SERIAL);
 await tool('Applications','Installed Apps');
 await p.getByText('UNO Q Studio · real board applications').click();
 const tag=Date.now().toString(36), py='py'+tag,native='c'+tag,owned=new Set();
 console.log('UNO Q',process.env.DOMINO_BOARD_TEST,py,native);
 async function action(name,op,fail=false){
 await p.fill('#pkg-name',name);
 if(op==='remove'){assert(owned.has(name));p.once('dialog',d=>d.accept())}
 const response=p.waitForResponse(r=>r.url().endsWith('/lab')&&JSON.parse(r.request().postData()).action===op,{timeout:110000});
 await p.locator('#manager').getByText(op,{exact:true}).click();
 const res=await (await response).json();
 if(op==='install'&&!res.error)owned.add(name);
 await p.waitForFunction(()=>['ok','error'].includes(document.querySelector('#pkg-result').dataset.status));
 const result=await p.innerText('#pkg-result');console.log(name,op,result.slice(-215));
 assert.equal(await p.getAttribute('#pkg-result','data-status'),fail?'error':'ok',result);
 return result
 }
 try{
 if(process.env.RUST_SOURCE){
 await p.selectOption('#pkg-runtime','rust');
 const source=await p.inputValue('#pkg-editor');
 const download=p.waitForEvent('download',{timeout:95000});
 await action(native,'build');
 const data=require('fs').readFileSync(await (await download).path());
 assert.equal(data.readUInt16LE(18),183);
 await action(native,'install');await action(native,'start');
 await p.waitForTimeout(1500);
 const count=s=>Number([...s.matchAll(/Rust (\d+)/g)].at(-1)[1]);
 const initial=count(await action(native,'logs'));
 await p.fill('#pkg-editor','fn main() { missing(); }');
 assert.match(await action(native,'update',true),/missing/);
 await p.waitForTimeout(1200);
 assert(count(await action(native,'logs'))>initial);
 await p.fill('#pkg-editor',source.replace('Rust {tick}','Revision {tick}'));
 await action(native,'update');await p.waitForTimeout(1300);
 assert.match(await action(native,'logs'),/Revision 1/);
 return
 }
 if(process.env.NATIVE_SOURCE){
 const select=async lang=>p.selectOption('#pkg-runtime',lang);
 await select('c');
 const download=p.waitForEvent('download',{timeout:95000});
 await action(native,'build');
 const data=require('fs').readFileSync(await (await download).path());
 assert.equal(data.readUInt16LE(18),183);
 await action(native,'install');await action(native,'start');
 await p.waitForTimeout(1400);const before=await action(native,'logs');assert.match(before,/C 1/);
 await select('cpp');const cpp=await p.inputValue('#pkg-editor');
 await p.fill('#pkg-editor','int main( {');await action(native,'update',true);
 await p.waitForTimeout(1200);const still=await action(native,'logs');assert.notEqual(before,still);assert.match(still,/C 2/);
 await select('c');await action(py,'install');await action(py,'start');
 await p.waitForTimeout(2200);
 const count=s=>Number([...s.matchAll(/C (\d+)/g)].at(-1)[1]);
 const peer=count(await action(py,'logs'));
 await select('cpp');await p.fill('#pkg-editor','int main(){return 7;}');
 assert.match(await action(native,'update',true),/replacement exited/);
 await p.waitForTimeout(1300);
 const restored=count(await action(native,'logs'));
 await p.waitForTimeout(1300);
 assert(count(await action(native,'logs'))>restored);
 assert(count(await action(py,'logs'))>peer+2);
 await p.fill('#pkg-editor',cpp);await action(native,'update');await p.waitForTimeout(1400);
 assert.match(await action(native,'logs'),/C\+\+ 1/);return
 }
 if(process.env.PINS){
 await p.selectOption('#pkg-pin','10');
 await p.fill('#pkg-editor',require('fs').readFileSync('applications/scripts/pulse.py','utf8'));
 await action(py,'install');await action(py,'start');
 await p.selectOption('#pkg-runtime','native');await p.setInputFiles('#pkg-bin',process.env.TMPDIR+'/pulse');
 await action(native,'install',true);await p.selectOption('#pkg-pin','11');await action(native,'install');await action(native,'start');
 const levels=[new Set(),new Set()];
 for(let i=0;i<10;i++){
 const pins=JSON.parse(await p.innerText('#telemetry')).pins;
 for(const [j,pin] of [10,11].entries())if(pins[pin])levels[j].add(pins[pin].value);
 await p.waitForTimeout(410)
 }
 console.log('Independent reads',levels);
 for(const key of [py,native]){
 const log=await action(key,'logs');assert.match(log,/pin=1/);assert.match(log,/pin=0/)
 }
 for(const l of levels)assert.equal(l.size,2);
 return
 }
 await action(py,'install');
 await p.fill('#pkg-editor','if broken');await action(py,'update',true);
 await action(py,'start');
 await p.selectOption('#pkg-runtime','native');
 await p.setInputFiles('#pkg-bin',process.env.TMPDIR+'/count-c');
 await action(native,'install');await action(native,'start');
 const before=await action(native,'logs');
 await p.selectOption('#pkg-runtime','python');await p.fill('#pkg-editor','raise RuntimeError("rollback test")');
 await action(py,'update',true);await p.waitForTimeout(1200);
 const afterFail=await action(py,'logs');await p.waitForTimeout(1300);
 assert.notEqual(await action(py,'logs'),afterFail);
 await p.fill('#pkg-editor','import time\nwhile True:\n print("new",time.monotonic(),flush=True)\n time.sleep(1)');
 await action(py,'update');assert.match(await action(py,'logs'),/new/);
 const after=await action(native,'logs');
 const last=s=>Number([...s.matchAll(/C (\d+)/g)].pop()[1]);assert(last(after)>last(before));
 await p.selectOption('#pkg-runtime','native');await p.setInputFiles('#pkg-bin',process.env.TMPDIR+'/count-cpp');
 const first=await action(py,'logs');
 await action(native,'update');assert.match(await action(native,'logs'),/C\+\+/);
 await p.waitForTimeout(1300);assert.notEqual(await action(py,'logs'),first);
 }finally{for(const n of owned){await action(n,'stop');await action(n,'remove')}}
}
