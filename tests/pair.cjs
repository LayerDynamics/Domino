const assert=require('node:assert/strict'),fs=require('node:fs');
module.exports=async(p,tool)=>{
 await tool('System','Firmware');
 await p.locator('#rv32 summary').click();
 const get=async id=>JSON.parse(await p.innerText('#cpu-'+id+' pre'));
 const cmd=async(id,op,file,fail=false)=>{
 const group=p.locator('#cpu-'+id);
 if(file)await group.locator('input').setInputFiles(file);
 if(['flash','restore','erase'].includes(op))p.once('dialog',d=>d.accept());
 const r=p.waitForResponse(r=>r.url().endsWith('/lab')&&JSON.parse(r.request().postData()).op==='cpu');
 await group.getByText(op,{exact:true}).click();const j=await(await r).json();
 console.log(id,op,j.error||j.result);assert.equal(!!j.error,fail);
 if(fail)assert.match(j.error,/invalid image/i);
 return j
 };
 const folder=process.env.CARGO_TARGET_DIR+'/rv32/';
 const a=folder+'service.c.bin',b=folder+'user.cpp.bin';
 for(const id of ['A','B'])assert.equal((await get(id)).bytes,0,'Use a clean controller pair');
 await cmd('A','flash',a);await cmd('B','flash',b);
 for(const [peer,id,file] of [['A','B',a],['B','A',b]]){
 await cmd(id,'backup');await cmd(id,'hold');
 const x=await get(peer);await p.waitForTimeout(1150);const y=await get(peer);
 assert.equal(x.boot,y.boot);assert(y.counter>x.counter&&y.edges>x.edges);assert.equal((await get(id)).counter,0);
 console.log(peer+' advanced while '+id+' reset',x,y);
 await cmd(id,'flash',file);await p.waitForTimeout(750);
 const old=await get(id);assert(old.counter>0);assert.equal(old.fault,0);
 const invalid=await cmd(id,'flash',{name:'bad.bin',mimeType:'application/octet-stream',buffer:Buffer.alloc(4)},true);
 await p.waitForTimeout(750);const after=await get(id);
 assert.equal(old.boot,after.boot);assert(after.counter>old.counter);console.log('invalid image rejected',invalid.error);
 await cmd(id,'erase');await cmd(id,'restore');
 const image=await cmd(id,'download');assert.deepEqual(Buffer.from(image.result),fs.readFileSync(id==='A'?a:b));
 await p.waitForTimeout(900);const z=await get(id);assert(z.counter>0);assert.equal(z.counter,z.edges*(id==='A'?1:3));
 assert.equal((await get(peer)).boot,x.boot);
 }
}
