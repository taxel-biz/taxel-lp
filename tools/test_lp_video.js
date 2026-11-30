// 集客改善LPの紹介動画：自動で止めた動画は、見える状態に戻ったら再開する。利用者が止めた・最後まで見た動画は再開しない。
//   python -m http.server 8765 --bind 127.0.0.1  （taxel-lp で）
//   PW=<playwright のパス> node tools/test_lp_video.js
const assert = require("assert");
const { chromium } = require(process.env.PW || "playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";

async function open(ctx, path) {
  const p = await ctx.newPage();
  await p.route(/googletagmanager|fonts\.|unpkg/, r => r.abort());
  await p.goto(BASE + path, { waitUntil: "load" });
  return p;
}
const state = p => p.evaluate(() => { const v = document.getElementById("txv"); return { paused: v.paused, ended: v.ended }; });
const events = (p, re) => p.evaluate(src => (window.dataLayer || []).filter(x => x[0] === "event" && new RegExp(src).test(x[1])).map(x => x[1]), re.source);
const toVideo = p => p.evaluate(() => document.getElementById("txv").scrollIntoView({ block: "center" }));
const toTop = p => p.evaluate(() => window.scrollTo(0, 0));
const wait = (p, ms) => p.waitForTimeout(ms);

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 375, height: 812 } });
  let n = 0;
  for (const path of ["/shukyaku/", "/lp/shukyaku/?v=o"]) {
    // 1 自動で止めた → 戻ったら再開
    let p = await open(ctx, path);
    await toVideo(p); await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, false, path + " 見えたら自動再生");
    await toTop(p); await wait(p, 800);
    assert.strictEqual((await state(p)).paused, true, path + " 見えなくなったら止まる");
    await toVideo(p); await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, false, path + " 戻ったら再開する");
    assert.deepStrictEqual(await events(p, /^lp_video_play$/), ["lp_video_play"], path + " 再生は1回だけ送る");
    await p.close(); n++;

    // 2 利用者が止めた（OS・イヤホンのボタンなど＝ページ上の操作なし）→ 戻っても再開しない
    p = await open(ctx, path);
    await toVideo(p); await wait(p, 1500);
    await p.evaluate(() => document.getElementById("txv").pause());
    await toTop(p); await wait(p, 800);
    await toVideo(p); await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, true, path + " 利用者が止めたら再開しない");
    await p.close(); n++;

    // 3 裏のタブで開いた（見える位置にある）→ 表に出たら再生
    p = await open(ctx, path);
    await p.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
      Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "hidden" });
    });
    await toVideo(p); await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, true, path + " 裏のタブでは再生しない");
    await p.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
      Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "visible" });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, false, path + " 表に出たら再生する");
    await p.close(); n++;

    // 3b 裏のタブ → 表に出たが自動再生が断られた → lp_video_autoplay_ng を1回送る
    p = await open(ctx, path);
    await p.evaluate(() => {
      HTMLMediaElement.prototype.play = function () { return Promise.reject(new DOMException("blocked", "NotAllowedError")); };
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
    });
    await toVideo(p); await wait(p, 1000);
    await p.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await wait(p, 800);
    assert.deepStrictEqual(await events(p, /autoplay_ng/), ["lp_video_autoplay_ng"], path + " 断られたら1回送る");
    await p.close(); n++;

    // 3c 表のタブで自動再生が断られた → タブを切り替えて戻っても、試し直さない・失敗も1回だけ
    p = await open(ctx, path);
    await p.evaluate(() => {
      window.__tries = 0;
      HTMLMediaElement.prototype.play = function () { window.__tries++; return Promise.reject(new DOMException("blocked", "NotAllowedError")); };
    });
    await toVideo(p); await wait(p, 1000);
    await p.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
      document.dispatchEvent(new Event("visibilitychange"));
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await wait(p, 800);
    assert.strictEqual(await p.evaluate(() => window.__tries), 1, path + " 表のタブで断られたら試し直さない");
    assert.deepStrictEqual(await events(p, /autoplay_ng/), ["lp_video_autoplay_ng"], path + " 失敗は1回だけ送る");
    await p.close(); n++;

    // 3d 裏のタブ → 表に出て断られた → その後に見え方が変わっても（しきい値をまたぐ）試し直さない
    p = await open(ctx, path);
    await p.evaluate(() => {
      window.__tries = 0;
      HTMLMediaElement.prototype.play = function () { window.__tries++; return Promise.reject(new DOMException("blocked", "NotAllowedError")); };
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
    });
    await toVideo(p); await wait(p, 800);
    await p.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await wait(p, 500);
    // 動画の上端を画面の上端に合わせてから、高さの45%だけ進める＝見えている割合が 1 → 約0.55（0.6 をまたぐ）
    const ratio = await p.evaluate(async () => {
      const v = document.getElementById("txv"), h = v.getBoundingClientRect().height;
      window.scrollBy(0, v.getBoundingClientRect().top);
      await new Promise(r => setTimeout(r, 400));
      window.scrollBy(0, h * 0.45);
      await new Promise(r => setTimeout(r, 400));
      const r2 = v.getBoundingClientRect();
      return (Math.min(r2.bottom, innerHeight) - Math.max(r2.top, 0)) / r2.height;
    });
    assert.ok(ratio > 0.5 && ratio < 0.6, path + " 見えている割合 " + ratio);
    await wait(p, 600);
    assert.strictEqual(await p.evaluate(() => window.__tries), 1, path + " 裏のタブ→断られた後、見え方が変わっても試し直さない");
    assert.deepStrictEqual(await events(p, /autoplay_ng/), ["lp_video_autoplay_ng"], path + " 失敗は1回だけ（裏のタブ）");
    await p.close(); n++;

    // 3e 最初の再生が始まる前（読み込み中）に見えなくなった → 失敗とは数えず、また見えたら試す
    p = await open(ctx, path);
    await p.evaluate(() => {
      window.__tries = 0;
      const v = document.getElementById("txv");
      let fake = true, rej = null;
      Object.defineProperty(v, "paused", { configurable: true, get: () => fake });
      v.play = function () {   // 読み込み中のまま（playing は来ない）
        window.__tries++; fake = false; v.dispatchEvent(new Event("play"));
        return new Promise((res, j) => { rej = j; });
      };
      v.pause = function () {  // 止めると、待っていた play() は AbortError で終わる（ブラウザと同じ）
        // ブラウザは pause イベントと AbortError を「後のタスク」で出す（その場では出さない）。同じ順番にする
        if (fake) return; fake = true;
        const j = rej; rej = null;
        setTimeout(() => { v.dispatchEvent(new Event("pause")); if (j) j(new DOMException("interrupted", "AbortError")); }, 0);
      };
    });
    await toVideo(p); await wait(p, 800);
    await toTop(p); await wait(p, 800);
    await toVideo(p); await wait(p, 800);
    assert.strictEqual(await p.evaluate(() => window.__tries), 2, path + " 読み込み中に止めたら、また見えたとき試す");
    assert.deepStrictEqual(await events(p, /autoplay_ng/), [], path + " 自分で止めた分は失敗に数えない");
    await p.close(); n++;

    // 4 最後まで見た → 戻っても最初から流し直さない
    p = await open(ctx, path);
    await toVideo(p); await wait(p, 1500);
    // シークせずに最後まで流す（python -m http.server は Range に応じないので速度で縮める）
    await p.evaluate(() => { document.getElementById("txv").playbackRate = 16; });
    await p.waitForFunction(() => document.getElementById("txv").ended, null, { timeout: 15000 });
    await toTop(p); await wait(p, 800);
    await toVideo(p); await wait(p, 1500);
    assert.strictEqual((await state(p)).paused, true, path + " 最後まで見たら再開しない");
    await p.close(); n++;
  }
  await b.close();
  console.log("OK: lp video " + n + " tests");
})().catch(e => { console.error("FAIL:", e.message); process.exit(1); });
