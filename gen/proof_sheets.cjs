// node gen/proof_sheets.cjs [--screenshots] [review/schematic.html]
// Requires Playwright, Chrome or Chromium (CHROME_BIN for a custom path) and Poppler.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { execFileSync } = require('node:child_process');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const args = process.argv.slice(2);
const html = path.resolve(args.find(a => !a.startsWith('--')) || path.join(root, 'review/schematic.html'));
assert(html.endsWith('.html'), 'Expected an HTML sheet set');
const output = html.replace(/\.html$/, '.pdf');
const screenshots = path.join(root, '.build/sheets');

// Run inside Chrome. Use painted positions so nested SVG transforms and actual
// font metrics are taken into account. Ignore the very edges of text boxes.
function inspect() {
    const errors = [];
    for (const section of document.querySelectorAll('section.sheet')) {
        const svg = section.querySelector('figure.sch > .scroll > svg');
        const frame = svg.getBoundingClientRect();
        const scale = svg.getScreenCTM().a;
        const issue = msg => errors.push(section.id + ' ' + msg);
        if (!scale || !frame.height) issue('empty diagram');
        const wrap = svg.parentElement;
        if (wrap.scrollWidth > wrap.clientWidth + 1) issue('diagram clipped');
        const labels = [];
        for (const e of svg.querySelectorAll('text, rect, circle, path, polyline, polygon, line, ellipse')) {
            if (e.closest('defs, marker, symbol') || !e.getClientRects().length) continue;
            const r = e.getBoundingClientRect();
            const name = e.textContent.trim() || e.outerHTML.slice(0, 75);
            if (r.left < frame.left - .5 || r.right > frame.right + .5 ||
                r.top < frame.top - .5 || r.bottom > frame.bottom + .5) issue('out of bounds ' + name);
            if (e.localName !== 'text') continue;
            const box = {name, l:r.left + .2*scale, r:r.right - .2*scale,
                         t:r.top + .6*scale, b:r.bottom - .6*scale};
            for (const prev of labels) {
                if (box.l < prev.r && box.r > prev.l && box.t < prev.b && box.b > prev.t)
                    issue('overlapping labels ' + prev.name + ' / ' + name);
            }
            labels.push(box);
        }
        for (const wire of svg.querySelectorAll('path, line, polyline')) {
            if (!wire.closest('.w') || !wire.getClientRects().length) continue;
            const r = wire.getBoundingClientRect();
            const near = labels.filter(b => b.l < r.right && b.r > r.left && b.t < r.bottom && b.b > r.top);
            if (!near.length) continue;
            const matrix = wire.getScreenCTM();
            const length = wire.getTotalLength();
            // A bent wire's bounding box can cover a whole circuit. Test its
            // centerline at one drawing unit intervals against label interiors.
            for (let i = 0; i <= length && near.length; i++) {
                const {x,y} = wire.getPointAtLength(i).matrixTransform(matrix);
                for (let j = near.length - 1; j >= 0; j--) {
                    const b = near[j];
                    if (x > b.l && x < b.r && y > b.t && y < b.b) {
                        issue('wire through ' + b.name + ' ' + wire.outerHTML.slice(0, 100));
                        near.splice(j, 1);
                    }
                }
            }
        }
    }
    return errors;
}

async function checkNavigation(page, ids) {
    const links = page.locator('section.sheet').first().locator('figure.sch svg a[href^="#"]');
    const targets = await links.evaluateAll(all => all.map(a => a.getAttribute('href').slice(1)));
    assert.deepEqual(new Set(targets), new Set(ids.slice(1)), 'Overview needs a link to every circuit');
    for (const id of ids.slice(1)) {
        await links.nth(targets.indexOf(id)).click({timeout: 3000});
        await page.waitForURL(url => url.hash === '#' + id, {timeout: 3000});
    }
    await page.setViewportSize({width: 375, height: 800});
    const overflow = await page.evaluate(() => {
        const errors = [];
        if (document.documentElement.scrollWidth > innerWidth + 1) errors.push('page wider than phone');
        for (const box of document.querySelectorAll('figure.sch .scroll')) {
            if (box.scrollWidth <= box.clientWidth + 1) continue;
            box.scrollLeft = box.scrollWidth;
            if (!['auto','scroll'].includes(getComputedStyle(box).overflowX) || box.scrollLeft < 1)
                errors.push('cannot pan ' + box.closest('.sheet').id);
        }
        return errors;
    });
    assert.equal(overflow.length, 0, overflow.join('\n'));
}

async function print(page, ids) {
    await page.setViewportSize({width: 1587, height: 1123});
    await page.emulateMedia({media: 'print'});
    const errors = await page.evaluate(inspect);
    assert.equal(errors.length, 0, errors.join('\n'));
    const pdf = await page.pdf({format: 'A3', landscape: true, printBackground: true, preferCSSPageSize: true});
    // Remove wall-clock metadata without shifting any offsets in the PDF.
    const info = pdf.subarray(0, pdf.indexOf('endobj')).toString('latin1');
    pdf.write(info.replace(/\/(CreationDate|ModDate) \(D:[^)]*\)/g, m => ' '.repeat(m.length)), 'latin1');
    const read = (...flags) => execFileSync('pdfinfo', [...flags, '-'], {input: pdf, encoding: 'utf8'});
    const summary = read();
    assert.equal(Number(summary.match(/^Pages:\s+(\d+)/m)?.[1]), ids.length, 'Expected one PDF page per function');
    assert.match(summary, /Page size:\s+119\d.* x 84\d.* pts \(A3\)/);
    const dests = read('-dests');
    const linked = [...pdf.toString('latin1').matchAll(/\/Dest \/([\w.-]+)/g)].map(m => m[1]);
    for (const [index,id] of ids.entries()) {
        if (index === 0 && !linked.includes(id)) continue;
        assert(linked.includes(id), 'Missing PDF link to ' + id);
        const row = dests.split('\n').find(line => line.endsWith('"' + id + '"'));
        assert.equal(parseInt(row, 10), index + 1, 'Wrong PDF destination for ' + id);
    }
    assert(!read('-url').includes('file:') && !pdf.includes('file:///'), 'Local path in PDF');
    fs.writeFileSync(output, pdf);
    console.log(`Passed layout, phone scrolling and navigation checks. Printed ${ids.length} A3 sheets to ${output}`);
}

(async () => {
    const executablePath = process.env.CHROME_BIN ||
        ['/usr/bin/google-chrome', '/usr/bin/chromium'].find(f => fs.existsSync(f));
    const browser = await chromium.launch({executablePath});
    try {
        const page = await browser.newPage({viewport: {width: 1600, height: 1100}});
        await page.goto(pathToFileURL(html).href);
        await page.evaluate(() => document.fonts.ready);
        const sheets = page.locator('section.sheet');
        const ids = await sheets.evaluateAll(nodes => nodes.map(s => s.id));
        assert(ids.length > 1 && ids.every(id => /^[\w-]+$/.test(id)) && ids.length === new Set(ids).size,
            'Each sheet needs a unique ID');
        if (args.includes('--screenshots')) {
            fs.mkdirSync(screenshots, {recursive: true});
            for (const [i,id] of ids.entries())
                await sheets.nth(i).screenshot({path: path.join(screenshots, id + '.png')});
        }
        const errors = await page.evaluate(inspect);
        assert.equal(errors.length, 0, errors.join('\n'));
        await checkNavigation(page, ids);
        await print(page, ids);
    } finally {
        await browser.close();
    }
})().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
