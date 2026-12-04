async page => {
  // Diagram slide for the headless TLDraw page built by tldraw-setup.sh. Usage (page served on :8802):
  //   playwright-cli open --browser=chromium http://localhost:8802/ && playwright-cli resize 1280 720 && playwright-cli run-code --filename=tl-slide.js && playwright-cli screenshot --filename=shots/04-flow.png
  // EDIT SLIDE: nodes (boxes), edges (arrows), notes (free text). Colors: black grey red green blue light-blue orange violet. Changed part: color 'red', fill 'semi'.
  const SLIDE = {
    notes: [{ x: 0, y: -80, text: 'Order save: before vs after', size: 'l' },
            { x: 0, y: 120, text: 'BEFORE: no validation, bad input returns 500', color: 'grey' },
            { x: 330, y: 400, text: '1  Focus here: the new validation step', color: 'red' }],
    nodes: [{ id: 'ui', x: 0, y: 0, w: 200, h: 90, text: 'UI form' }, { id: 'api', x: 400, y: 0, w: 200, h: 90, text: 'POST /orders' },
            { id: 'db', x: 800, y: 0, w: 200, h: 90, text: 'DB' },
            { id: 'ui2', x: 0, y: 280, w: 200, h: 90, text: 'UI form' },
            { id: 'val', x: 400, y: 280, w: 230, h: 90, text: 'validateOrder()', color: 'red', fill: 'semi' },
            { id: 'api2', x: 830, y: 280, w: 200, h: 90, text: 'POST /orders' }, { id: 'db2', x: 1230, y: 280, w: 200, h: 90, text: 'DB' }],
    edges: [{ from: 'ui', to: 'api' }, { from: 'api', to: 'db' }, { from: 'ui2', to: 'val' },
            { from: 'val', to: 'api2', color: 'red', label: 'valid' }, { from: 'api2', to: 'db2' }],
  };
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 20000 });
  await page.evaluate((S) => {
    const { createShapeId: sid, toRichText: rt } = window.__tl, e = window.editor, ids = {};
    e.selectAll().deleteShapes(e.getSelectedShapeIds());
    for (const n of S.nodes) { ids[n.id] = sid(n.id);
      e.createShape({ id: ids[n.id], type: 'geo', x: n.x, y: n.y, props: { geo: 'rectangle', w: n.w, h: n.h, color: n.color || 'black', fill: n.fill || 'none', size: 'm', richText: rt(n.text) } }); }
    for (const n of S.notes) e.createShape({ id: sid(), type: 'text', x: n.x, y: n.y, props: { richText: rt(n.text), color: n.color || 'black', size: n.size || 'm', autoSize: true } });
    for (const ed of S.edges) { const a = sid(); const mid = { x: .5, y: .5 };
      e.createShape({ id: a, type: 'arrow', x: 0, y: 0, props: { color: ed.color || 'black', size: 'm', ...(ed.label ? { richText: rt(ed.label) } : {}) } });
      e.createBindings([{ fromId: a, toId: ids[ed.from], type: 'arrow', props: { terminal: 'start', normalizedAnchor: mid, isExact: false, isPrecise: false } },
                        { fromId: a, toId: ids[ed.to], type: 'arrow', props: { terminal: 'end', normalizedAnchor: mid, isExact: false, isPrecise: false } }]); }
    e.setCurrentTool('select'); e.selectNone(); e.zoomToFit({ animation: { duration: 0 }, inset: 60 });
  }, SLIDE);
  await page.waitForTimeout(800);
}
