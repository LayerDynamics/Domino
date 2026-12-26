// Use isolated profiles. Stop the device process before the offline phase.
const assert=require('node:assert/strict');
module.exports=async (p,phase)=>{
 if(phase==='recover-note'){
 await p.locator('#quick').getByText('Memories',{exact:true}).click();
 await p.locator('#events').waitFor({state:'attached'});
 }
 await p.getByText(/Notebook ·/).click();
 const local=p.locator('#local-book'),notes=p.locator('#notes');
 const run=async fn=>{
 const reply=p.waitForResponse(r=>r.url().endsWith('/lab')&&['replica','memory'].includes(JSON.parse(r.request().postData()).op));
 await fn();const j=await(await reply).json();console.log(phase,j.error||j.result.map(x=>x.text));return j
 };
 const save=async text=>{await p.fill('#note',text);await run(()=>p.locator('#notebar button').first().click());await notes.getByText(text,{exact:false}).first().waitFor()};
 const sync=async()=>{p.once('dialog',d=>d.accept());return run(()=>p.getByText('Sync both notebooks').click())};
 const choose=async()=>run(()=>local.check());
 if(phase==='recover-note'){
 await p.fill('#note','petal');
 const found=await run(()=>p.locator('#notebar button').nth(1).click());
 assert.deepEqual(found.result.map(x=>x.text),['shared petal']);
 await notes.getByText(/shared petal/).waitFor();
 await choose();
 const fs=require('node:fs'),path=process.env.DOMINO_LAB+'/notebook.pending';
 require('node:child_process').execFileSync('mkfifo',[path]);
 const committed=path.replace(/pending$/,'json'),before=fs.readFileSync(committed);
 try{
 await p.fill('#note','failed draft');
 assert.match((await run(()=>p.locator('#notebar button').first().click())).error,/regular notebook/);
 assert.deepEqual(fs.readFileSync(committed),before);
 }finally{fs.unlinkSync(path)}
 fs.writeFileSync(path,'{"notes":[', {flag:'wx'});
 return
 }
 if(phase==='share'){
 await save('shared petal');await choose();await sync();await notes.getByText(/shared petal/).waitFor();return
 }
 if(phase==='offline'){
 assert.deepEqual((await choose()).result.map(n=>n.text),['shared petal']);await notes.getByText(/shared petal/).waitFor();p.once('dialog',d=>d.accept());
 await run(()=>notes.getByText('Forget').click());
 for(const t of ['desktop sprout','local mint','local sage'])await save(t);assert.match((await sync()).error,/unavailable/);return
 }
 if(phase==='merge')for(const t of ['device bloom','device leaf','device rose'])await save(t);
 const check=v=>assert.deepEqual(v.result.map(n=>n.text).sort(),['desktop sprout','device bloom','device leaf','device rose','local mint','local sage']);
 await choose();check(await sync());const localNotes=await sync();check(localNotes);const remote=await run(()=>local.uncheck());check(remote);
 assert.deepEqual(localNotes.result.map(n=>n.uid),remote.result.map(n=>n.uid));console.log('Identical order and context, deleted note absent after restart');
 await notes.getByText(/desktop sprout/).waitFor();assert.equal(await notes.getByRole('button',{name:'Forget'}).count(),6);
}
