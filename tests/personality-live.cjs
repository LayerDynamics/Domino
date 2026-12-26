// Run only with tests/personality-live.sh. The service targets are disposable.
const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const {setTimeout:sleep}=require('node:timers/promises');
const url='http://127.0.0.1:63064/';
const targets=process.argv.slice(2);
assert.equal(targets.length,2);
assert(targets.every(t=>/^[a-f0-9]{64}$/.test(t)));
const selector=process.env.C1_SELECTOR;
async function inspect(browser,i,second) {
  fs.writeFileSync(selector,targets[i]);
  const page=await browser.newPage();
  try {
    await page.goto(url);
    await page.locator('#quick').getByText('Personality',{exact:true}).click();
    await page.locator('#outlook summary').click();
    const history=await page.innerText('#history');
    const odds=async()=>parseFloat(await page.locator('#probabilities tr').nth(1).locator('td').last().innerText());
    const start=await odds();
    const name=(i?'Less':'More')+' looking around';
    async function feedback(expected) {
      const response=page.waitForResponse(r=>r.url().endsWith(i?'/less-curious':'/more-curious'));
      await page.getByRole('button',{name,exact:true}).click();
      const data=await (await response).json();
      assert.equal(data.result,expected);
      await page.locator('#feedback').getByText(expected==='saved'?/Remembered/:/Wait 30/).waitFor();
      assert.equal(data.profile.feedback,second?2:1);
      return data;
    }
    const data=await feedback('saved');
    if(!second)await feedback('cooldown');
    const end=await odds();
    assert(i?end<start:end>start);
    const stage=await page.innerText('#stage');
    console.log(url,'Personality',history,stage,name,start,end,data.profile.feedback);
    if(second) {
      await page.locator('#quick').getByText('Activity',{exact:true}).click();
      const choice=await page.locator('#decisions li').first().innerText();
      assert.match(choice,/energy/);
      console.log('Activity',choice);
    }
    return {history,start,end};
  } finally {await page.close()}
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const a=await inspect(browser,0,false), b=await inspect(browser,1,false);
    assert.equal(a.history,b.history);
    assert.equal(a.start,b.start);
    await sleep(31500);
    const c=await inspect(browser,0,true), d=await inspect(browser,1,true);
    assert.equal(c.start,a.end);
    assert.equal(d.start,b.end);
    console.log('Personality matched start, cooldown rejected, recovery passed',c.end,d.end);
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
