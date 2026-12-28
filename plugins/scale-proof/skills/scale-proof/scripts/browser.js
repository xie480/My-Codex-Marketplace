/** 浏览器自检，仅服务内置合成文档和同源缓存脚本，不接受外部地址。 */
'use strict';

const http = require('node:http');
const { once } = require('node:events');
const { chromium } = require('playwright');
const { performance } = require('node:perf_hooks');
const cycles = 8;
const visits = 3;
const viewport = { width: 1280, height: 800 };
const fixture = `<!doctype html><meta charset="utf-8"><title>Fixture</title>
<h1>Inventory list</h1><button>Open</button><output>List</output><script src="/app.js"></script>`;
const script = `
const output = document.querySelector('output');
const button = document.querySelector('button');
let active;
let ready;
let actions = 0;
let returns = 0;
// 详情页监听器只在本次挂载期有效。
function onDetail() {
    actions++;
}
// 在用户点击后切换路由，完成内容更新后等到下一次绘制机会。
function navigate(event) {
    const start = event.timeStamp;
    if (button.textContent === 'Open') {
        history.pushState(null, '', '/detail');
        active = new AbortController();
        window.addEventListener('detail', onDetail, {signal: active.signal});
        ready = new Promise(resolve => paint(true, start, resolve));
    } else {
        // 真正遍历历史记录，回退的计时包含等待 popstate。
        ready = new Promise(resolve => {
            window.addEventListener('popstate', () => {
                returns++;
                active.abort();
                active = null;
                paint(false, start, resolve);
            }, {once: true});
            history.back();
        });
    }
}
// 根据目标视图更新内容并将双帧代理时延交给本次动作。
function paint(opening, start, resolve) {
    button.textContent = opening ? 'Back' : 'Open';
    output.textContent = opening ? 'Item 42' : 'List';
    requestAnimationFrame(() => requestAnimationFrame(() => resolve(performance.now() - start)));
}
button.addEventListener('click', navigate);
`;

/** 按浏览器版本和固定视口返回自检预算，授权由测试调用者声明。 */
function plan(version) {
    const load = {phase: 'browser', samples: visits, budgets: {loadMs: 4000, lcpMs: 4000, cls: 0.1}};
    return {
        approved_isolated: false, environment: 'Chrome_' + version.replaceAll('.', '_'),
        dataset: 'singleItem', rows: 1, mix: 'openThenBack', command: 'node browser.js run',
        script: 'browser.js', days: 1, limits: {...viewport, cycles, visits},
        stages: {
            cold: {...load, api: 'coldList'},
            warm: {...load, api: 'warmList'},
            route: {api: 'detail', phase: 'browser', samples: cycles, budgets: {openMs: 1000, backMs: 1000}},
            recovery: {api: 'recovery', phase: 'browser', samples: 1, budgets: {extraListeners: 0}}
        }
    };
}

/** 在文档开始时监听 LCP 候选与布局偏移，只有支持的类型才有值。 */
function observe() {
    window.metrics = {lcpMs: null, cls: null};
    let first = 0;
    let last = 0;
    let score = 0;
    for (const type of ['largest-contentful-paint', 'layout-shift']) {
        if (!PerformanceObserver.supportedEntryTypes.includes(type)) continue;
        if (type === 'layout-shift') window.metrics.cls = 0;
        // CLS 使用无近期输入的最大会话窗口，窗口上限 5 秒、间隔小于 1 秒。
        new PerformanceObserver(list => {
            for (const item of list.getEntries()) {
                if (type === 'largest-contentful-paint') {
                    window.metrics.lcpMs = item.startTime;
                } else if (!item.hadRecentInput) {
                    if (!score || item.startTime - last >= 1000 || item.startTime - first >= 5000) {
                        score = 0;
                        first = item.startTime;
                    }
                    score += item.value;
                    last = item.startTime;
                    window.metrics.cls = Math.max(window.metrics.cls, score);
                }
            }
        }).observe({type, buffered: true});
    }
}

/** 从当前页面读取导航和同源资源证据，不保留 URL。 */
function readLoad() {
    const nav = performance.getEntriesByType('navigation')[0];
    const app = performance.getEntriesByName(location.origin + '/app.js')[0];
    return {...window.metrics, loadMs: nav.loadEventEnd, ttfbMs: nav.responseStart,
        transferBytes: app.transferSize, bodyBytes: app.decodedBodySize,
        resourceMs: app.duration, resourceCount: performance.getEntriesByType('resource').length};
}

/** 使用 CDP 对称回收后读取堆、DOM、监听器数，保留原始前后值。 */
async function memory(session) {
    await session.send('HeapProfiler.collectGarbage');
    const dom = await session.send('Memory.getDOMCounters');
    const heap = await session.send('Runtime.getHeapUsage');
    return {listeners: dom.jsEventListeners, bytes: heap.usedSize, nodes: dom.nodes};
}

/** 单独测量一次实际点击，返回应用记录的路由就绪耗时。 */
async function click(page, name, expected) {
    await page.getByRole('button', {name}).click();
    await page.locator('output').filter({hasText: expected}).waitFor();
    const duration = await page.evaluate('ready');
    if (await page.locator('output').textContent() !== expected) throw Error('wrong content');
    return duration;
}

/** 多轮往返后对账监听器和卸载行为，返回交互与恢复窗口。 */
async function routes(page) {
    const session = await page.context().newCDPSession(page);
    const start = performance.now();
    const before = await memory(session);
    const samples = [];
    for (let i = 0; i < cycles; i++) {
        const openMs = await click(page, 'Open', 'Item 42');
        await page.evaluate("dispatchEvent(new Event('detail'))");
        const backMs = await click(page, 'Back', 'List');
        await page.evaluate("dispatchEvent(new Event('detail'))");
        samples.push({openMs, backMs});
    }
    const after = await memory(session);
    const seconds = (performance.now() - start) / 1000;
    const recovery = {beforeBytes: before.bytes, afterBytes: after.bytes,
        beforeNodes: before.nodes, afterNodes: after.nodes, beforeListeners: before.listeners,
        afterListeners: after.listeners, extraListeners: Math.max(0, after.listeners - before.listeners)};
    return {
        route: {seconds, samples, assertions: {returned: await page.evaluate("location.pathname === '/'"),
            popstateCount: await page.evaluate('returns') === cycles}},
        recovery: {seconds, samples: [recovery], assertions: {oncePerVisit: await page.evaluate('actions') === cycles}}
    };
}

/** 在新上下文首次加载后再次导航，用服务端计数核实浏览器缓存。 */
async function run(browser) {
    let hits = 0;
    // 只向回环客户端返回两个内置资源，禁用其他连接和外部依赖。
    const server = http.createServer((req, res) => {
        const asset = req.url === '/app.js';
        if (asset) hits++;
        res.writeHead(asset || req.url === '/' ? 200 : 404, {
            'Content-Type': asset ? 'text/javascript' : 'text/html',
            'Cache-Control': asset ? 'public,max-age=3600' : 'no-store',
            'Content-Security-Policy': "default-src 'none'; script-src 'self'"
        });
        res.end(asset ? script : fixture);
    });
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const url = 'http://127.0.0.1:' + server.address().port;
    const windows = {};
    try {
        for (let i = 0; i < visits; i++) {
            const context = await browser.newContext({viewport, serviceWorkers: 'block'});
            await context.addInitScript(observe);
            const page = await context.newPage();
            page.setDefaultTimeout(5000);
            for (const phase of ['cold', 'warm']) {
                const start = performance.now();
                const previous = hits;
                await page.goto(url);
                await page.getByRole('button', {name: 'Open'}).waitFor();
                // 固定采样截止点，只覆盖此静态文档的首屏候选。
                await page.waitForTimeout(450);
                const sample = await page.evaluate(readLoad);
                sample.serverHits = hits - previous;
                const row = windows[phase] ??= {seconds: 0, samples: [], assertions: {cache: true}};
                row.seconds += (performance.now() - start) / 1000;
                row.samples.push(sample);
                row.assertions.cache &&= sample.bodyBytes > 0 && (phase === 'cold'
                    ? sample.serverHits === 1 && sample.transferBytes > 0
                    : sample.serverHits === 0 && sample.transferBytes === 0);
            }
            if (i === visits - 1) Object.assign(windows, await routes(page));
            await context.close();
        }
        return {measured_at: new Date().toISOString(), windows, environment: plan(browser.version()).environment};
    } finally {
        server.close();
        server.closeAllConnections();
    }
}

/** 仅支持读取计划和执行本机夹具，确保退出时关闭独立浏览器。 */
async function main() {
    const action = process.argv[2];
    if (!['plan', 'run'].includes(action)) throw Error('expected plan or run');
    const browser = await chromium.launch({channel: 'chrome', headless: true});
    try {
        console.log(JSON.stringify(action === 'plan' ? plan(browser.version()) : await run(browser)));
    } finally {
        await browser.close();
    }
}

main();
