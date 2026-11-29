// Usage:
//   node render.js stills 1.2 5 10 ...   -> build/still_<t>.jpg
//   node render.js video                 -> build/video_silent.mp4
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');

const FPS = 30;
const dir = __dirname, build = path.join(dir, 'build');

(async () => {
  const [mode, ...rest] = process.argv.slice(2);
  const tl = JSON.parse(fs.readFileSync(path.join(build, 'timeline.json'), 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + path.join(dir, 'render.html'));
  await page.evaluate(async (tl) => {
    await Promise.all(['700', '800', '900'].map(w => document.fonts.load(`${w} 40px Mont`)));
    await Promise.all(['600', '800'].map(w => document.fonts.load(`${w} 40px Inter`)));
    init(tl);
  }, tl);

  if (mode === 'stills') {
    for (const t of rest) {
      const url = await page.evaluate(t => frame(+t), t);
      fs.writeFileSync(path.join(build, `still_${t}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
    }
  } else {
    const n = Math.ceil(tl.duration * FPS);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', path.join(build, 'video_silent.mp4')],
      { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) {
      const url = await page.evaluate(t => frame(t, .92), i / FPS);
      if (!ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`frame ${i}/${n}`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
