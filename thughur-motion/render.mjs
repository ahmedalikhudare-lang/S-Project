// Renders index.html frame-by-frame into an MP4 (1080x1920).
// usage: node render.mjs [--fps 60] [--out out/video.mp4] [--audio out/sfx.wav] [--stills 1,2.5,8]
import { createRequire } from 'node:module';
import { spawn, execSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require(path.join(execSync('npm root -g').toString().trim(), 'playwright'));
const dir = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > -1 ? process.argv[i + 1] : d; };
const fps = +arg('--fps', 60);
const out = path.resolve(dir, arg('--out', 'out/video.mp4'));
const audio = arg('--audio', null);
const stills = arg('--stills', null);

mkdirSync(path.dirname(out), { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
await page.goto('file://' + path.join(dir, 'index.html') + '?render=1');
await page.waitForFunction(() => window.READY === true);
const DURATION = await page.evaluate(() => window.T_END);

if (stills) {
  const sdir = path.resolve(dir, 'out/stills');
  mkdirSync(sdir, { recursive: true });
  for (const t of stills.split(',').map(Number)) {
    await page.evaluate(t => window.renderAt(t), t);
    await page.screenshot({ path: path.join(sdir, `t${t.toFixed(2).padStart(6, '0')}.png`) });
  }
  await browser.close();
  process.exit(0);
}

const ffArgs = ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-'];
if (audio) ffArgs.push('-i', path.resolve(dir, audio));
ffArgs.push('-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart');
if (audio) ffArgs.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
ffArgs.push(out);
const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
const total = Math.round(DURATION * fps);
for (let f = 0; f < total; f++) {
  await page.evaluate(t => window.renderAt(t), f / fps);
  const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
}
ff.stdin.end();
await new Promise(r => ff.on('close', r));
await browser.close();
console.log('wrote', out);
