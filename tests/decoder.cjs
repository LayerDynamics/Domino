const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true});
 try{
 const p=await b.newPage();
 p.setDefaultTimeout(7500);
 await p.goto('http://127.0.0.1:63064/');
 await p.locator('nav').getByText('Modules').click();
 await p.locator('#tabs').getByText('Installed Drivers').click();
 const panel=p.locator('#native-drivers');
 for(const test of ['live','offline','recovered']){
   if(test==='offline')await p.route('**/lab',route=>route.request().postDataJSON().op==='native-decoder'?route.fulfill({json:{error:'forced offline'}}):route.continue());
   if(test==='recovered')await p.unroute('**/lab');
   await panel.getByText('Read deskcpu').click();
   const out=panel.locator('output');
   await out.filter({hasText:test==='offline'?'forced offline':'decoded'}).waitFor();
   const text=await out.innerText();
   console.log(test,text);
   if(test==='offline'){assert.equal(text,'forced offline');continue}
   const m=text.match(/^deskcpu cpuss0-thermal raw (-?\d+) gain 1 decoded (-?[.\d]+) C$/);
   assert(m);assert.equal(Number(m[1])/1000,Number(m[2]));
 }
 }finally{await b.close()}
})();
