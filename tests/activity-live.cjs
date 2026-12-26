// Read-only companion activity test against the attached UNO Q.
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {setTimeout: sleep} = require('node:timers/promises');
const url = 'http://127.0.0.1:63064/';
function status() {
  assert(process.env.ANDROID_SERIAL?.trim(), "Set ANDROID_SERIAL");
  return JSON.parse(execFileSync('adb', ['-s',process.env.ANDROID_SERIAL,'shell','-T',
    '~/domino/companionctl status'], {timeout:10000, encoding:'utf8'}));
}
async function activity(page) {
  await page.locator('#quick').getByText('Activity',{exact:true}).click();
  await page.waitForSelector('#decisions li');
  const count = Number((await page.innerText('#idle')).match(/Idle · (\d+)/)[1]);
  const rows = await page.locator('#decisions li').allTextContents();
  assert(rows.length > 0 && rows.length <= 6);
  assert.equal(new Set(rows).size,rows.length);
  console.log(url,'Activity',count,rows[0]);
  return {count,rows};
}
module.exports = async function(browser, page) {
  const first = await activity(page);
  const repeat = await activity(page);
  assert.deepEqual(first, repeat);
  await page.close();
  const closed = status();
  const deadline = Date.now()+110000;
  let next = closed;
  while (next.idle_events === closed.idle_events && Date.now()<deadline) {
    await sleep(3000);
    next = status();
  }
  assert(next.idle_events > closed.idle_events);
  console.log('UI closed, device idle events',closed.idle_events,next.idle_events);
  const reopened = await browser.newPage();
  await reopened.goto(url);
  const current = await activity(reopened);
  assert(current.count > first.count);
  assert(current.rows.includes(first.rows[0]));
  assert(current.rows[0].includes(next.decisions.at(-1)[2]));
  await reopened.context().setOffline(true);
  await reopened.getByText('Board offline',{exact:true}).waitFor({timeout:30000});
  assert(await reopened.locator('aside').isHidden());
  await reopened.context().setOffline(false);
  await reopened.locator('aside').waitFor({timeout:30000});
  const recovered = await activity(reopened);
  assert(recovered.count >= current.count && recovered.rows.includes(current.rows[0]));
  console.log('Activity repeated selection, close/reopen and browser offline recovery passed');
};
