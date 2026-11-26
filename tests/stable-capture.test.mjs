import test from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { PNG } from 'pngjs';
import { captureStableImage } from '../runners/playwright/stable-capture.mjs';

test('bounded Chromium capture samples only the requested ROI and retains the final stable PNG', async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({viewport:{width:100,height:80},deviceScaleFactor:2});
  await page.setContent('<style>*{margin:0} #modal{position:absolute;left:8px;top:8px;width:20px;height:20px}</style><div id="modal"></div>');
  const screenshot = page.screenshot.bind(page);
  const crop = { x:16,y:16,width:40,height:40 };
  const settings = { intervalMs:16,maxSamples:4 };
  let colors=[], samples=0, last;
  page.screenshot=async options=>{
    const color=colors[samples++];
    await page.evaluate(({color,samples})=>{
      document.body.style.backgroundColor=samples%2?'yellow':'green';
      document.querySelector('#modal').style.backgroundColor=color;
    },{color,samples});
    last=await screenshot(options);
    return last;
  };
  async function run(sequence, extra={}) {
    colors=sequence;samples=0;
    return captureStableImage(page,settings,crop,performance.now()+4000,extra.signal,new Set());
  }
  const stable=await run(['red','blue','blue']);
  assert.equal(samples,3);
  assert.equal(stable.stability.diffRatio,0);
  assert.equal(stable.actual,last);
  assert.equal(PNG.sync.read(last).width,200);
  const unstable=await run(['red','blue','red','blue']);
  assert.equal(unstable.blocked,'CAPTURE_UNSTABLE');
  assert.equal(unstable.stability.samples,4);
  assert.equal(unstable.stability.diffRatio,1);
  const controller=new AbortController();controller.abort();
  await assert.rejects(run(['red'],{signal:controller.signal}),{code:'CANCELLED'});
  assert.equal(samples,0);
  await page.setContent('<input autocomplete="one-time-code">');
  const sensitive=await run([]);
  assert.equal(sensitive.blocked,'SENSITIVE_CAPTURE');
  assert.equal(samples,0);
});
