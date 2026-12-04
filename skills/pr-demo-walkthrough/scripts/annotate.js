async page => {
  // Red markers for presentation screenshots. Usage: playwright-cli run-code --filename=annotate.js && playwright-cli screenshot --filename=shots/NN-after.png
  // EDIT MARKS: one entry per marker. selector = any Playwright selector (css, text=..., role=button[name="Save"], [data-testid=x]).
  // dir = where the arrow comes from: down | up | left | right. Pick the side with empty space, then look at the screenshot and re-aim if needed.
  const MARKS = [
    { selector: '[data-testid=save-btn]', label: 'Click here', dir: 'right' },
    { selector: '[data-testid=status]',   label: 'Status now says Saved (HTTP 200)', dir: 'down' },
  ];
  const boxes = [];
  for (const m of MARKS) {
    const loc = page.locator(m.selector).first();
    await loc.scrollIntoViewIfNeeded();
    boxes.push({ ...m, b: await loc.boundingBox() });
  }
  await page.evaluate((boxes) => {
    document.getElementById('__demo_overlay')?.remove();
    const NS = 'http://www.w3.org/2000/svg', RED = '#e11', root = document.createElement('div');
    root.id = '__demo_overlay';
    root.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647';
    const svg = document.createElementNS(NS, 'svg');
    svg.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;overflow:visible';
    svg.innerHTML = `<defs><marker id="dm" markerUnits="userSpaceOnUse" markerWidth="18" markerHeight="18" refX="16" refY="9" orient="auto"><path d="M0,0 L18,9 L0,18 z" fill="${RED}"/></marker></defs>`;
    root.append(svg);
    boxes.forEach(({ b, label, dir }, i) => {
      const pad = 6, r = document.createElementNS(NS, 'rect');
      Object.entries({ x: b.x - pad, y: b.y - pad, width: b.width + 2 * pad, height: b.height + 2 * pad, rx: 6, fill: 'none', stroke: RED, 'stroke-width': 4 }).forEach(([k, v]) => r.setAttribute(k, v));
      const cx = b.x + b.width / 2, cy = b.y + b.height / 2, len = 80, g = pad + 4;
      const [sx, sy, ex, ey] = { down: [cx, b.y + b.height + len, cx, b.y + b.height + g], up: [cx, b.y - len, cx, b.y - g],
        right: [b.x + b.width + len, cy, b.x + b.width + g, cy], left: [b.x - len, cy, b.x - g, cy] }[dir || 'down'];
      const l = document.createElementNS(NS, 'line');
      Object.entries({ x1: sx, y1: sy, x2: ex, y2: ey, stroke: RED, 'stroke-width': 4, 'marker-end': 'url(#dm)' }).forEach(([k, v]) => l.setAttribute(k, v));
      svg.append(r, l);
      const t = document.createElement('div');
      t.textContent = `${i + 1}  ${label}`;
      const pos = { down: `left:${sx}px;top:${sy + 6}px;transform:translateX(-50%)`, up: `left:${sx}px;top:${sy - 44}px;transform:translateX(-50%)`,
        right: `left:${sx + 8}px;top:${sy - 18}px`, left: `left:${sx - 8}px;top:${sy - 18}px;transform:translateX(-100%)` }[dir || 'down'];
      t.style.cssText = `position:absolute;${pos};background:${RED};color:#fff;font:600 18px system-ui;padding:8px 14px;border-radius:8px;white-space:nowrap`;
      root.append(t);
    });
    document.body.append(root);
  }, boxes);
}
