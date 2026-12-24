/* 記事の共通計測（設計書 deliverables/seo_taxel_20261127/08 §5-0）
   - scroll_depth：25/50/75/90%
   - cta_click：LP などへのリンクのクリック。link_url＝行き先の pathname、from＝リンクの ?from= の値
   読み込み：<script src="/assets/js/track.js" defer></script>（インラインの TARGETS は使わない） */
(function () {
  var G = function (n, p) { try { if (window.gtag) window.gtag("event", n, p || {}); } catch (e) {} };

  var hit = {};
  function depth() {
    var h = document.documentElement.scrollHeight - window.innerHeight;
    if (h <= 0) return;
    var p = Math.round((window.scrollY / h) * 100);
    [25, 50, 75, 90].forEach(function (t) {
      if (p >= t && !hit[t]) { hit[t] = 1; G("scroll_depth", { percent: t }); }
    });
  }
  var tick;
  addEventListener("scroll", function () {
    if (tick) return;
    tick = setTimeout(function () { tick = null; depth(); }, 250);
  }, { passive: true });
  depth();

  var PATHS = ["/shukyaku/", "/karte/", "/yoyaku/", "/download/", "/shindan/", "/seminar/"];
  document.addEventListener("click", function (ev) {
    try {
      var a = ev.target && ev.target.closest ? ev.target.closest("a") : null;
      if (!a) return;
      var href = a.getAttribute("href") || "";
      var u = new URL(href, window.location.href);
      var counted = href.indexOf("#contact") !== -1 ||
        PATHS.some(function (p) { return u.pathname.indexOf(p) === 0; });
      if (!counted) return;
      G("cta_click", {
        link_url: u.pathname,
        link_text: (a.innerText || "").trim().slice(0, 40),
        from: u.searchParams.get("from") || ""
      });
    } catch (e) {}
  }, true);

  /* aff_click（2026-12-24〜）：商品のリンク・ボタンのクリック。リンクの URL は書き換えない（ASP の配ったまま）
     - data-product＝商品の名前（mf・freee・taxnap・yayoi…）、data-pos＝置き場所（top・section・section_price…）
     - data-product が無くても、a8.net・moshimo.com へのリンクは数える（product＝"asp"）
     - affiliate＝1 なら紹介料の出るリンク。article＝記事の path */
  var ASP = /(^|\.)(a8\.net|moshimo\.com)$/i;
  document.addEventListener("click", function (ev) {
    try {
      var a = ev.target && ev.target.closest ? ev.target.closest("a") : null;
      if (!a) return;
      var u = new URL(a.getAttribute("href") || "", window.location.href);
      var isAsp = ASP.test(u.hostname);
      var product = a.getAttribute("data-product");
      if (!product && !isAsp) return;
      G("aff_click", {
        product: product || "asp",
        pos: a.getAttribute("data-pos") || "",
        affiliate: (a.getAttribute("data-aff") === "1" || isAsp) ? 1 : 0,
        link_host: u.hostname,
        article: window.location.pathname
      });
    } catch (e) {}
  }, true);
})();
