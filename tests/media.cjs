const assert=require('node:assert/strict');
module.exports=async(p,tool)=>{
 const input=async(k,v)=>p.fill('#f-'+k,String(v));
 const run=async action=>{
 await p.locator('[data-action="'+action+'"]').click();
 await p.waitForFunction(()=>['ok','error'].includes(document.querySelector('#result').dataset.status));
 const message=await p.innerText('#result');console.log(action,message.slice(0,190));assert.equal(await p.getAttribute('#result','data-status'),'ok',message);return message
 };
 await p.waitForSelector('aside');console.log(await p.innerText('#history'),await p.innerText('#idle'));
 await p.getByText('Memories',{exact:true}).click();
 console.log(await p.innerText('#events'));
 await p.getByText(/Notebook ·/).click();await p.fill('#note','Desk plant is named Fern');
 await p.click('#notebar button:first-child');await p.waitForSelector('#notes:has-text("Fern")');
 await p.fill('#note','plant');await p.click('#notebar button:nth-child(2)');await p.waitForTimeout(200);assert.match(await p.innerText('#notes'),/Fern/);
 await tool('Intelligence','Compute Modules');await run('compact');assert.match(await p.innerText('#telemetry'),/compact/);
 await tool('Intelligence','Local AI Providers');await input('message','What is the name of my desk plant?');assert.match(await run('ask'),/Fern/i);await input('message','What is its name again?');assert.match(await run('ask'),/Fern/i);
 await run('clear');
 await p.locator('nav').getByText('Companion',{exact:true}).click();
 await p.getByText('Memories',{exact:true}).click();if(!await p.isVisible('#note'))await p.getByText(/Notebook ·/).click();
 await p.fill('#note','Fern');await p.click('#notebar button:nth-child(2)');
 const note=p.locator('#notes div').filter({hasText:'Desk plant is named Fern'});
 await note.first().waitFor();
 assert.equal(await note.count(),1,'Use a clean test notebook');
 p.once('dialog',d=>d.accept());await note.getByRole('button',{name:'Forget'}).click();
 await note.waitFor({state:'detached'});await p.reload();
 await p.locator('nav').getByText('Companion',{exact:true}).click();
 await p.getByText('Memories',{exact:true}).click();if(!await p.isVisible('#note'))await p.getByText(/Notebook ·/).click();
 await p.fill('#note','Fern');await p.click('#notebar button:nth-child(2)');
 await p.waitForSelector('#notes:has-text("No notes.")');console.log('Fern absent after reload');
 await tool('Intelligence','Speech');assert.match(await run('speak'),/audio samples/);await run('cancel');
 await p.uncheck('#route');
 for(const [file,pattern] of [['voice.wav',/^Wake .*Domino,? look at me/i],['test.wav',/^No wake/]]){
 await p.setInputFiles('#audio',process.env.TMPDIR+'/'+file);
 assert.match(await run('listen'),pattern)
 }
 await tool('Intelligence','Vision');assert.deepEqual(JSON.parse(await run('capture')).center,[10,12]);await input('x',21);assert.deepEqual(JSON.parse(await run('capture')).center,[21,12]);
}
