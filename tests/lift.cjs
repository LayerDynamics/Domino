// Read-only operator preview on the running Domino desktop.
const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true});
 try{
 const p=await b.newPage({viewport:{width:720,height:720}});
 p.setDefaultTimeout(9000);
 await p.goto('http://127.0.0.1:63064/');
 await p.locator('nav').getByText('Robotics').click();
 await p.locator('#tabs').getByText('Motion Sequences').click();
 await p.getByText('R5 · Guided lift and head rotation').click();
 const report=p.locator('#r5-report'), slider=p.getByLabel('Inspect R5 motion');
 const check=async word=>{
   await p.getByText('Preview R5 motion').click();
   await report.filter({hasText:word}).waitFor();
   console.log(await report.innerText());
 };
 await check('3760 / 3760 ms · drop 38 mm');
 for(const [i,expected] of [[0,'pitch 6° · roll -4° · yaw 18°'],[36,'drop 0 mm · pitch 0° · roll 0° · yaw 0°'],[37,'drop 0.25 mm']]){
   await slider.fill(String(i));
   console.log(await report.innerText());
   assert((await report.innerText()).includes(expected));
 }
 await p.fill('#f-end_pitch','1');
 await check('Invalid pose');
 assert(await slider.isHidden());
 await p.fill('#f-end_drop','0');
 await check('pitch 1°');
 await p.getByText('Neck geometry and load').click();
 await p.getByText('Path, actuator and supply comparison').click();
 for(const [field,value,words] of [['rail_a',3,['501 poses','220.5 mV','over current budget']],['loop_mohm',20,['88.2 mV','within drop budget']],['height_mm',120,['intersects']]]){
   await p.fill('#f-'+field,String(value));
   await p.getByText(field==='height_mm'?'Sweep to pose':'Sweep cycle',{exact:true}).click();
   const result=p.locator('#sweep-report');
   await result.filter({hasText:words[0]}).waitFor();
   const t=await result.innerText();
   console.log(t);
   for(const word of words)assert(t.includes(word));
 }
 }finally{await b.close()}
})();
