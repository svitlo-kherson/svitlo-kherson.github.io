/* img/skyline-{n,d,x}.svg — the Kherson skyline for the headers of all pages: night, day, whole city without light.
   Drawn with the houses of index.html (nwHouse, fsOld, fsShip), so a change of a house there needs: node scripts/skyline.js
   The tile repeats sideways: 384 px of a phone show its middle with the frigate. No boats, no numbers, no snow. */
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..'), page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const cut = (a, b) => { const i = page.indexOf(a), j = page.indexOf(b, i); if (i < 0 || j < 0) throw new Error('not found in index.html: ' + a); return page.slice(i, j); };
const code = cut('const NWW=', '/* «Світло зараз» (31.12, the owner: a schoolchild') + cut('const NWT=[', '\n') + '\n' + cut('const FSP=', 'function footStreet(');
const draw = new Function('NY', code + `
    const T = NWT, mid = [{...T[1], w: 66, g: 9}, {...T[2], g: 13}, {o: 'turret', w: 74, h: 52, p: 6, g: 16}, {o: 'ship', w: 42, h: 104, g: 16}, ...(NY ? [{o: 'tree', w: 64, h: 112, g: 14}] : []), {o: 'atlas', w: 80, h: 46, p: 7, g: 13}, {...T[4], w: 50, g: 9}, {...T[5], w: 66, g: 14}];
    const L = [{...T[0], g: 11}, {...T[5], w: 70, g: 14}, {...T[3], g: 10}, {...T[4], h: 98, g: 16}, {...T[0], w: 74, g: 12}], R = [{...T[3], g: 12}, {...T[2], h: 108, g: 14}, {...T[1], w: 72, g: 10}, {...T[0], g: 16}, {...T[3], w: 74, h: 76, g: 11}];
    const all = [...L, ...mid, ...R], sum = a => a.reduce((s, t) => s + t.w + t.g, 0), W = sum(L) + sum(mid) + sum(R), c0 = sum(L) + (NY ? sum(mid.slice(0, 4)) + 32 : sum(mid.slice(0, 3)) + 21), G = 128, H = 150;
    const V = {n: {'--n-ov': '#121a42a0', '--n-of': '#080d22d0', '--n-g0': '#1a2140', '--n-g1': '#222a4c', '--n-tm': '#a9b2d6', '--n-sa': '#c08a5c', '--n-cu': '#6e4632', '--n-pe': '#8d95b8', '--n-gn': '#5c3a4a', '--n-ob': '#171d3a', '--n-sn': '#0000'},
      d: {'--n-ov': '#0000', '--n-of': '#2a344a8c', '--n-g0': '#5f7f9c', '--n-g1': '#7896b0', '--n-tm': '#fff', '--n-sa': '#cd8d57', '--n-cu': '#7a4a30', '--n-pe': '#c5c9d3', '--n-gn': '#a5564a', '--n-ob': '#9cc6e6', '--n-sn': '#0000'}};
    V.x = V.n;
    const one = m => {
      nwN = 0;
      const lit = m === 'n', Y = FSY[m === 'd' ? 'd' : 'n'];
      let s = '';
      /* far blocks behind */
      for (let k = 0, q = 0; q < W; k++) { const w = 26 + k * 17 % 22, h = 54 + k * 37 % 44; s += \`<rect x="\${q}" y="\${G - h}" width="\${Math.min(w, W - q)}" height="\${h}" fill="\${m === 'd' ? '#a9cbe6' : '#2c2f66'}" opacity=".6"/>\`; q += w + k * 7 % 9; }
      let x = W / 2 - c0;   /* the frigate is exactly in the middle; a house on the edge is drawn on both sides */
      for (const t of all) {
        const c = t.o && t.p ? Y.h[t.p] : [];
        for (const X of x < 0 ? [x, x + W] : x + t.w > W ? [x, x - W] : [x]) s += \`<g transform="translate(\${X.toFixed(1)} \${G})">\${t.o === 'ship' ? fsShip(lit, Y) : t.o === 'tree' ? fsTree(lit, m !== 'd') : t.o ? fsOld(t, m !== 'x', lit, Y).replace(/var\\(--n-(w0|w1|r)\\)/g, (_, k) => c[{w0: 0, w1: 1, r: 2}[k]]) : nwHouse(t, t.w, m === 'x' ? 'off' : lit ? 'on' : 'day', lit)}</g>\`;
        x += t.w + t.g;
      }
      s = s.replace(/<rect class="snow"[^>]*\\/>|<path class="snow"[^>]*\\/>/g, '').replace(/url\\(#nwLm\\)/g, 'url(#nwLi)');
      s = s.replace(/var\\((--n-[a-z0-9]+)\\)/g, (a, k) => V[m][k] || a);
      const g = \`<defs><radialGradient id="nwGl"><stop offset="0" stop-color="#ffc64a" stop-opacity=".45"/><stop offset="1" stop-color="#ffb83a" stop-opacity="0"/></radialGradient><linearGradient id="nwLi" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="\${lit ? '#ffe9a0' : '#e8f6ff'}"/><stop offset="1" stop-color="\${lit ? '#ffc03c' : '#8fc3e6'}"/></linearGradient><radialGradient id="ftBl"><stop offset="0" stop-color="#4aa8ff" stop-opacity=".45"/><stop offset="1" stop-color="#4aa8ff" stop-opacity="0"/></radialGradient><linearGradient id="ftPe" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fd0ff"/><stop offset="1" stop-color="#2f6fd0"/></linearGradient></defs>\`;
      const q = m === 'd' ? ['#d5dde6', '#8fa3bd', '#7db7df'] : ['#4a4f86', '#2a3160', '#22284f'];
      return \`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 \${W} \${H}" width="\${W}" height="\${H}">\${g}\${s}<path d="M0 \${G - 1}H\${W}v8H0z" fill="\${q[0]}"/><path d="M0 \${G + 6}H\${W}v4H0z" fill="\${q[1]}"/><path d="M0 \${G + 10}H\${W}v14H0z" fill="\${q[2]}"/></svg>\`;
    };
    return {n: one('n'), d: one('d'), x: one('x')};
`);
const old = draw(false), ny = draw(true), out = {...old, 'n-ny': ny.n, 'd-ny': ny.d, 'x-ny': ny.x};   /* ny: the city Christmas tree in the middle, for the holidays */
for (const k in out) {
    const left = out[k].match(/var\([^)]*\)|undefined|NaN/);
    if (left) throw new Error('unresolved ' + left[0]);
    fs.writeFileSync(path.join(root, 'img', `skyline-${k}.svg`), out[k]);
    console.log(k, out[k].length);
  }
