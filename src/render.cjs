'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { once } = require('node:events');
const { setImmediate: tick } = require('node:timers/promises');
const { prepare, frameAt } = require('./draw.cjs');

// 端末上の表示や図解は冒頭の数秒だけ動く。残りは字幕と進捗を保つ。
const durations = { counter: 32, strip: 12, dip: 12, flow: 32, displayPhone: 22, laptop: 17, stepDiagram: 40 };

async function writeVideo(cut, total) {
  let pixels;
  const [name] = cut.op;
  const moving = name === 'acting' || (name === 'displayPhone' && cut.op[1].startsWith('press'))
    ? cut.frames : durations[name] || 0;
  const changes = name === 'acting'
    ? new Set(cut.op[3].map(([ratio]) => Math.ceil(ratio * (cut.frames - 1))))
    : new Set();
  for (let i = 0; i < cut.frames; i++) {
    if (i <= moving || changes.has(i) || i % 12 === 0 || i === cut.frames - 1) {
      pixels = frameAt(cut, i, total).data();
    }
    if (!process.stdout.write(pixels)) await once(process.stdout, 'drain');
  }
}

function check(cut, total) {
  const offsets = new Set([0, Math.floor(cut.frames / 2), cut.frames - 1]);
  if (cut.op[0] === 'counter') {
    for (let i = 1; i < Math.min(33, cut.frames); i += 4) offsets.add(i);
  }
  if (cut.op[0] === 'acting') {
    for (const [ratio] of cut.op[3]) offsets.add(Math.ceil(ratio * (cut.frames - 1)));
  }
  for (const i of offsets) {
    frameAt(cut, i, total).getContext('2d').getImageData(0, 0, 1, 1);
  }
}

function preview(cut, total, dir, index) {
  const name = cut.id + '-' + (index + 1) + '.jpg';
  const frame = frameAt(cut, cut.frames - 1, total);
  fs.writeFileSync(path.join(dir, name), frame.toBuffer('image/jpeg', 91));
}

async function main() {
  const [source, mode] = process.argv.slice(2);
  if (!source || !['check', 'preview', 'video'].includes(mode)) {
    throw Error('python tools/build.py から起動してください。');
  }
  if (mode === 'video' && process.stdout.isTTY) throw Error('出力には映像用のパイプが必要です。');
  const { cuts, frames, fps } = JSON.parse(fs.readFileSync(source, 'utf8'));
  if (fps !== 24 || !frames || !cuts.length) throw Error('タイムラインが不正です。');
  await prepare();
  const dir = path.dirname(source);
  let pos = 0, index = 0;
  for (const [i, cut] of cuts.entries()) {
    if (cut.start !== pos || cut.frames < 1) throw Error('時間の不整合 ' + cut.id);
    index = cuts[i - 1]?.id === cut.id ? index + 1 : 0;
    try {
      if (mode === 'video') await writeVideo(cut, frames);
      else if (mode === 'preview') preview(cut, frames, dir, index);
      else check(cut, frames);
    } catch (e) {
      throw Error(cut.id + ' / ' + cut.op[0] + ' ' + e.message, { cause: e });
    }
    pos += cut.frames;
    if (i % 10 === 0) {
      await tick();
      global.gc?.();
    }
  }
  if (pos !== frames) throw Error('総フレーム数が一致しません。');
  console.error(mode + ' 完了  ' + cuts.length + ' カット');
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
