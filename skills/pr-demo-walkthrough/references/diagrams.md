# Diagram slides with TLDraw

Use a diagram for changes that are structural rather than visible: a new step in a request path, a moved responsibility, a new state. One concept per slide, 3-8 boxes, the changed part in red.

## One-time setup

```bash
bash "$SKILL_DIR/scripts/tldraw-setup.sh" .tldraw      # npm installs react, react-dom, tldraw, esbuild and bundles a headless page
```

This builds `.tldraw/site/index.html`, a full-screen TLDraw editor with the UI hidden that exposes `window.editor`. Verified with tldraw 5.6, React 19 and esbuild.

## Draw a slide

Edit only the `SLIDE` object at the top of `tl-slide.js` (copied into the walkthrough folder by `new-walkthrough.sh`):

```js
const SLIDE = {
  notes: [{ x: 0, y: -80, text: 'Order save: before vs after', size: 'l' },
          { x: 330, y: 400, text: '1  Focus here: the new validation step', color: 'red' }],
  nodes: [{ id: 'ui', x: 0, y: 0, w: 200, h: 90, text: 'UI form' },
          { id: 'val', x: 400, y: 0, w: 230, h: 90, text: 'validateOrder()', color: 'red', fill: 'semi' },
          { id: 'api', x: 830, y: 0, w: 200, h: 90, text: 'POST /orders' }],
  edges: [{ from: 'ui', to: 'val' }, { from: 'val', to: 'api', color: 'red', label: 'valid' }],
};
```

- Colors: `black`, `grey`, `red`, `green`, `blue`, `light-blue`, `orange`, `violet`. Give the changed element `color: 'red', fill: 'semi'`.
- Arrows are real bindings, so they stay attached to the boxes. Leave at least 250 px between boxes when an arrow has a label.
- A before/after diagram works well as two rows: the old path in black with a grey note, the new path below with the new piece in red.

Render it:

```bash
(python3 -m http.server 8802 --directory .tldraw/site >/dev/null 2>&1 &) ; sleep 1
playwright-cli open --browser=chromium http://localhost:8802/
playwright-cli resize 1280 720
playwright-cli run-code --filename=tl-slide.js
playwright-cli screenshot --filename=shots/04-flow.png
playwright-cli close
```

Use it in the manifest as a `diagram` step with `"shot": "shots/04-flow.png"`.

## Licence

TLDraw runs without a licence key on localhost (development mode) and shows a small "Get a license for production" watermark. That is fine for internal demos. Do not remove the watermark. For material published outside your team, check https://tldraw.dev/pricing, or draw the diagram another way (Mermaid, SVG, or a slide made in HTML and screenshotted).

## Reference

- Editor API and shapes: https://tldraw.dev/llms.txt (agent-friendly index of the docs)
- The `tldraw` npm package ships `DOCS.md` for the exact installed version.
