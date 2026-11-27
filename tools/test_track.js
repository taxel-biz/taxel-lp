// assets/js/track.js のテスト（node だけで動く。ブラウザの代わりに最小の偽物を置く）
//   node tools/test_track.js
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const src = fs.readFileSync(path.join(__dirname, "..", "assets", "js", "track.js"), "utf8");

function run({ withGtag }) {
  const events = [];
  const handlers = {};
  const doc = {
    documentElement: { scrollHeight: 2000 },
    addEventListener: (t, f) => { handlers["doc:" + t] = f; },
  };
  const win = {
    innerHeight: 800, scrollY: 0,
    location: { href: "https://www.taxel.biz/column/x/" },
    addEventListener: (t, f) => { handlers["win:" + t] = f; },
  };
  if (withGtag) win.gtag = (type, name, p) => events.push([name, p]);
  new Function("window", "document", "addEventListener", "URL", "setTimeout", src)(
    win, doc, win.addEventListener, URL, (f) => f());
  const click = (href, text) => {
    const a = { getAttribute: () => href, innerText: text };
    handlers["doc:click"]({ target: { closest: () => a } });
  };
  return { events, click, handlers, win };
}

// 1. from つきの LP リンクは cta_click に pathname と from を載せる
{
  const r = run({ withGtag: true });
  r.click("/shukyaku/?from=column_x_top", "無料で確かめる");
  const c = r.events.find((e) => e[0] === "cta_click");
  assert.ok(c, "cta_click が送られていない");
  assert.strictEqual(c[1].link_url, "/shukyaku/");
  assert.strictEqual(c[1].from, "column_x_top");
  assert.strictEqual(c[1].link_text, "無料で確かめる");
}
// 2. from が無いリンクは from=""
{
  const r = run({ withGtag: true });
  r.click("/karte/", "デモ");
  const c = r.events.find((e) => e[0] === "cta_click");
  assert.strictEqual(c[1].from, "");
}
// 3. 数えない行き先（他の記事など）は送らない
{
  const r = run({ withGtag: true });
  r.click("/column/y/", "関連記事");
  assert.strictEqual(r.events.filter((e) => e[0] === "cta_click").length, 0);
}
// 4. #contact を含むリンクは数える
{
  const r = run({ withGtag: true });
  r.click("/#contact", "お問い合わせ");
  assert.strictEqual(r.events.filter((e) => e[0] === "cta_click").length, 1);
}
// 5. gtag が無くても例外を出さない
{
  const r = run({ withGtag: false });
  r.click("/shukyaku/?from=a", "x");
}
// 6. 最後までスクロールすると scroll_depth 25/50/75/90
{
  const r = run({ withGtag: true });
  r.win.scrollY = 1200;
  r.handlers["win:scroll"]();
  const ps = r.events.filter((e) => e[0] === "scroll_depth").map((e) => e[1].percent);
  assert.deepStrictEqual(ps, [25, 50, 75, 90]);
}
console.log("OK: track.js 6 tests");
