// Against a dedicated local test profile. Temporarily withhold only the
// private launcher symlink, never rename ADB, the model, or a device file.
const assert=require('node:assert/strict'),fs=require('fs');
module.exports=async(p,tool)=>{
 const link=process.env.TMPDIR+'/only-model/adb',held=link+'.held';
 assert(fs.lstatSync(link).isSymbolicLink());assert(!fs.existsSync(held));
 p.setDefaultTimeout(35000);
 await tool('Intelligence','Compute Modules');
 await p.selectOption('#compute-target','uno-q');
 await tool('Intelligence','Local AI Providers');
 const ask=async(text,route,count)=>{
 await p.fill('#f-message',text);
 const reply=p.waitForResponse(r=>r.url().endsWith('/lab')&&JSON.parse(r.request().postData()).op==='ask');
 await p.locator('[data-action=ask]').click();
 const data=await(await reply).json();
 console.log(route,data.provider,data.route,data.prior_turns,data.result?.slice(0,125),data.error);
 assert.equal(data.route,route);assert.equal(data.provider,'llama.cpp');assert.equal(data.prior_turns,count);
 await p.locator('#answer-source').filter({hasText:route}).waitFor();
 assert.equal(await p.innerText('#result'),data.result);
 return data.result
 };
 assert.match(await ask('Finish this sentence: Water freezes into','UNO Q',0),/ice/i);
 fs.renameSync(link,held);
 try{await ask('What did it freeze into?','desktop fallback',1)}finally{fs.renameSync(held,link)}
 await ask('Repeat the previous answer.','UNO Q',2);
 console.log('recovered UNO Q route');
 await tool('Intelligence','Compute Modules');await p.selectOption('#compute-target','desktop');
 await tool('Intelligence','Local AI Providers');
 await ask('Say hello.','desktop',2);
}
