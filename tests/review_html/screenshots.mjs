// Opt-in local check of the two HTML files from samples.py. Only a private pipe is used.
import {spawn} from 'node:child_process'
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {once} from 'node:events'

const dir = resolve(process.argv[2])
const profile = mkdtempSync(join(tmpdir(), 'review-browser-'))
const browser = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless', '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
  '--disable-extensions', '--disable-sync', '--disable-component-update', '--disable-domain-reliability',
  '--remote-debugging-pipe', '--user-data-dir=' + profile, 'about:blank'
], {stdio:['ignore','ignore','ignore','pipe','pipe']})
const done = once(browser, 'exit')
const pending = new Map()
const remote = []
let sequence = 0
let buffer = ''
browser.stdio[4].setEncoding('utf8').on('data', chunk => {
  buffer += chunk
  const messages = buffer.split('\0')
  buffer = messages.pop()
  for (const raw of messages) {
    const msg = JSON.parse(raw)
    if (msg.method === 'Network.requestWillBeSent' && !msg.params.request.url.startsWith('file:'))
      remote.push(msg.params.request.url)
    if (!pending.has(msg.id)) continue
    const {resolve, reject} = pending.get(msg.id)
    pending.delete(msg.id)
    if (msg.error) reject(new Error(msg.error.message))
    else resolve(msg.result)
  }
})
function send(method, params = {}, sessionId) {
  const id = ++sequence
  return new Promise((resolve, reject) => {
    pending.set(id, {resolve, reject})
    browser.stdio[3].write(JSON.stringify({id, method, params, sessionId}) + '\0')
  })
}
const timeout = setTimeout(() => browser.kill(), 30000)
try {
  const {targetId} = await send('Target.createTarget', {url:'about:blank'})
  const {sessionId} = await send('Target.attachToTarget', {targetId, flatten:true})
  const page = (method, params) => send(method, params, sessionId)
  await page('Network.enable')
  await page('Network.setBlockedURLs', {urls:['http://*','https://*']})
  for (const name of ['short','long']) {
    const url = pathToFileURL(join(dir, name + '.html')).href
    for (const [width, height] of [[375,812],[1366,768]]) {
      await page('Emulation.setDeviceMetricsOverride', {width,height,deviceScaleFactor:1,mobile:width < 500})
      await page('Page.navigate', {url})
      const measure = await page('Runtime.evaluate', {returnByValue:true, awaitPromise:true, expression:`
        (async () => {
          while(location.href !== ${JSON.stringify(url)} || document.readyState !== 'complete')
            await new Promise(done => requestAnimationFrame(done))
          await document.fonts.ready
          const p = document.querySelector('header p')
          const bottom = selector => Math.ceil(document.querySelector(selector).getBoundingClientRect().bottom)
          return {width:innerWidth, height:innerHeight, pageWidth:document.documentElement.scrollWidth,
                  decision:p.textContent.endsWith('ですか？'), conclusion:bottom('header p'),
                  changes:bottom('ul'), figure:bottom('figure'),
                  labelsFit:[...document.querySelectorAll('svg text')].every(t=>t.getComputedTextLength()<88),
                  labelSize:Math.floor(document.querySelector('svg text').getBoundingClientRect().height)}
        })()`})
      const observed = measure.result.value
      console.log(name, JSON.stringify(observed))
      assert.equal(observed.width,width)
      assert.equal(observed.height,height)
      assert.equal(observed.pageWidth,width)
      assert(observed.decision && observed.conclusion < height && observed.changes < height)
      assert(observed.figure < height && observed.labelsFit && observed.labelSize >= 14)
      const {data} = await page('Page.captureScreenshot', {format:'png',captureBeyondViewport:false})
      writeFileSync(join(dir, name + '-' + width + 'x' + height + '.png'), Buffer.from(data,'base64'), {mode:0o600})
    }
  }
  assert.deepEqual(remote,[])
  console.log('No remote document requests')
} finally {
  await send('Browser.close').catch(() => {})
  await done
  clearTimeout(timeout)
  rmSync(profile, {recursive:true, force:true, maxRetries:6, retryDelay:150})
}
