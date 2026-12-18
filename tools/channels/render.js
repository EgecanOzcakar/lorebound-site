const { chromium } = require('playwright');
const [,, svg, png, w, h] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: +w, height: +h } });
  await p.goto('file://' + svg); await p.screenshot({ path: png }); await b.close();
})();
