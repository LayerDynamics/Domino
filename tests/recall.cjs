// Disposable local profile only. No connection to an owner's notebook.
const assert=require('node:assert/strict');
module.exports=async (p,tool)=>{
 p.setDefaultTimeout(35000);
 let last;
 const act=async action=>{
 const res=p.waitForResponse(r=>r.url().endsWith('/lab')&&JSON.parse(r.request().postData()).op!=='read');
 await p.locator('#actions [data-action="'+action+'"]').click();
 const data=last=await(await res).json();
 await p.waitForFunction(()=>['ok','error'].includes(document.querySelector('#result').dataset.status));
 const answer=await p.innerText('#result');console.log(action,data.provider,data.grounding,answer.slice(0,180));
 assert.equal(await p.getAttribute('#result','data-status'),'ok',answer);
 return answer
 };
 const save=async text=>{
 await p.fill('#note',text);await p.locator('#notebar button').first().click();
 await p.locator('#notes').getByText(text,{exact:false}).first().waitFor();
 };
 const ask=async q=>{await p.fill('#f-message',q);return act('ask')};
 if(process.env.REOPEN){
 await tool('Intelligence','Local AI Providers');
 assert.equal(await ask('What is the name of my desk plant?'),'Juniper');
 if(process.env.NO_MODEL){assert.equal(last.provider,'notebook');assert.match(await p.innerText('#answer-source'),/model unavailable/)}
 else assert.equal(last.provider,'llama.cpp');
 assert.match(await ask('What is my workbench fan called?'),/matching saved fact/);
 console.log('After restart: saved fact present, deleted subject unknown');return
 }
 await p.getByText(/Notebook ·/).click();
 await save('Desk plant is named Juniper');
 await p.fill('#note','plant');await p.locator('#notebar button').nth(1).click();
 await p.waitForTimeout(200);assert.match(await p.innerText('#notes'),/Juniper/);
 await tool('Intelligence','Compute Modules');await act('compact');
 await tool('Intelligence','Local AI Providers');
 assert.match(await ask('What is the name of my desk plant?'),/Juniper/i);
 assert.equal(last.provider,'llama.cpp');
 assert.match(await ask('What is its name again?'),/Juniper/i);
 console.log('Juniper follow-up confirmed');
 const memories=async()=>{
 await p.locator('nav').getByText('Companion',{exact:true}).click();
 await p.getByText('Memories',{exact:true}).click();if(!await p.isVisible('#note'))await p.getByText(/Notebook ·/).click();
 await p.locator('#notebar button').nth(2).click();
 };
 const query=()=>tool('Intelligence','Local AI Providers');
 const fresh=()=>require('node:crypto').randomBytes(5).toString('hex');
 const first=fresh(),replacement=fresh();
 await memories();
 await save('My workbench fan is called '+first);
 for(let i=0;i<6;i++)await save('Drawer '+i+' is '+fresh());
 await query();
 assert.equal(await ask("What's my desk plant called?"),'Juniper');
 assert.equal(await ask('What did I call my workbench fan?'),first);
 assert.equal(await ask('Remind me of its name again'),first);
 await memories();
 const row=text=>p.locator('#notes div').filter({hasText:text});
 p.once('dialog',d=>d.accept('My workbench fan is called '+replacement));
 await row(first).getByRole('button',{name:'Correct'}).click();
 await row(replacement).waitFor();assert.equal(await row(first).count(),0);
 await query();
 assert.equal(await ask('What is the name of my workbench fan?'),replacement);
 console.log('correction confirmed');
 await memories();p.once('dialog',d=>d.accept());
 await row(replacement).getByRole('button',{name:'Forget'}).click();await row(replacement).waitFor({state:'hidden'});
 await query();
 const unknown=async q=>{const a=await ask(q);assert.match(a,/don't have a matching saved fact/);assert(![first,replacement,'Juniper'].some(word=>a.includes(word)))};
 await unknown('What is the name of my workbench fan?');
 await unknown('What is its name again?');
 await unknown('What is the name of my kitchen plant?');
 console.log('unknown facts and deleted values rejected');
 await act('clear');
 assert((await ask('How do I calibrate my servo?')).length>1);
 assert.equal(last.provider,'llama.cpp');assert.equal(last.grounding,'conversation');
 await ask('What is your name?');assert.equal(last.provider,'llama.cpp');
 await p.reload();
 await query();await unknown('What did I call my workbench fan?');
 assert.equal(await ask('What is my desk plant named?'),'Juniper');
}
