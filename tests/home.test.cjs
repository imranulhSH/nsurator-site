// The homepage (redrawn 2026-12-31): src/home/nsuve/index.html (zh) and nsuve/en/index.html (en), written by
// scripts/build-home.py from src/nsuve and src/shared. These checks cover the parts that must not regress: the language
// choice shared with support / credits / privacy, the links out of the page, the fonts, what a first visit downloads,
// and what the pages may not show.
const assert = require('node:assert/strict');
const { readFileSync, existsSync, readdirSync } = require('node:fs');
const { execFileSync } = require('node:child_process');
const { join } = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const ROOT = join(__dirname, '..');
const HOME = join(ROOT, 'src/home');
const PAGES = { zh: 'nsuve/index.html', en: 'nsuve/en/index.html' };
const read = (lang) => readFileSync(join(HOME, PAGES[lang]), 'utf8');
const headScript = (html) => html.match(/<head>[\s\S]*?<script>([\s\S]*?)<\/script>/)[1];
const text = (html) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, ' ').replace(/<[^>]+>/g, ' ');

function boot(lang, { query = '', hash = '', saved = null, blocked = false, protocol = 'https:' } = {}) {
  const storage = new Map(saved === null ? [] : [['nsurator-site-lang', saved]]);
  const replaced = [];
  vm.runInNewContext(headScript(read(lang)), {
    URLSearchParams,
    location: { search: query, hash, protocol, replace: (to) => replaced.push(to) },
    localStorage: {
      getItem(k) { if (blocked) throw Error('blocked'); return storage.get(k) ?? null; },
      setItem(k, v) { if (blocked) throw Error('blocked'); storage.set(k, v); },
    },
    document: { documentElement: { classList: { add() {} } } },
  });
  return { storage, replaced };
}

test('the generated pages match their sources, in both copies', () => {
  for (const script of ['build-home.py', 'build-pages.py']) execFileSync('python3', [join(ROOT, 'scripts', script), '--check'], { cwd: ROOT });
});

for (const lang of ['zh', 'en']) {
  const other = lang === 'zh' ? 'en' : 'zh';
  const otherPath = other === 'en' ? '/nsuve/en/' : '/nsuve/';

  test(`${lang} homepage: ?lang wins over a saved choice, is saved, and moves to the other page when it differs`, () => {
    const same = boot(lang, { query: '?lang=' + lang, saved: other });
    assert.deepEqual(same.replaced, []);
    assert.equal(same.storage.get('nsurator-site-lang'), lang);
    const moved = boot(lang, { query: '?lang=' + other + '&from=app', hash: '#pricing', saved: lang });
    assert.deepEqual(moved.replaced, [otherPath + '?lang=' + other + '&from=app#pricing']);
    assert.equal(moved.storage.get('nsurator-site-lang'), other);
  });

  test(`${lang} homepage: no or invalid ?lang keeps the saved choice, else stays put; blocked storage never throws`, () => {
    for (const query of ['', '?lang=fr', '?lang=']) {
      assert.deepEqual(boot(lang, { query, saved: lang }).replaced, []);
      assert.deepEqual(boot(lang, { query, saved: other }).replaced, [otherPath + query]);
      assert.deepEqual(boot(lang, { query }).replaced, []);
    }
    assert.deepEqual(boot(lang, { blocked: true }).replaced, []);
    assert.deepEqual(boot(lang, { query: '?lang=' + other, blocked: true }).replaced, [otherPath + '?lang=' + other]);
  });

  test(`${lang} homepage: links out go to the shared pages in the same language, and every #link lands`, () => {
    const html = read(lang);
    const privacy = lang === 'zh' ? '/privacy.html?lang=zh#zh-hans' : '/privacy.html?lang=en#english';
    for (const href of [privacy, '/support.html?lang=' + lang, '/credits.html?lang=' + lang, '/support.html?lang=' + lang + '&amp;doc=oss#oss', '/support.html?lang=' + lang + '&amp;doc=terms#terms', lang === 'zh' ? '/guides/' : '/guides/en/']) {
      const plain = href.replace('/support.html?lang=en', '/en/support.html?lang=en').replace('/credits.html?lang=en', '/en/credits.html?lang=en');
      assert.ok(html.includes('href="' + href + '"') || html.includes('href="' + plain + '"'), lang + ' homepage links to ' + href);
    }
    assert.ok(html.includes('href="https://apps.apple.com/app/id6831920036"'), 'App Store link');
    assert.ok(html.includes('href="' + otherPath + '?lang=' + other + '"'), 'language switch');
    assert.equal(/<script[^>]+src=/.test(html), false, 'no external scripts');
    assert.match(html, new RegExp('<html lang="' + (lang === 'zh' ? 'zh-CN' : 'en') + '"'));
    const ids = new Set([...html.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]));
    for (const [, id] of html.matchAll(/ (?:href="#|aria-controls="|aria-labelledby=")([^"]+)"/g)) assert.ok(ids.has(id), '#' + id);
  });

  test(`${lang} homepage: every asset it names is there, and the films wait until they are needed`, () => {
    const html = read(lang);
    const refs = new Set([...html.matchAll(/\/home-assets\/([A-Za-z0-9._\/-]+\.(?:jpg|png|webp|svg|ttf|woff2|mp4))/g)].map((m) => m[1]));
    assert.ok(refs.size > 40);
    for (const r of refs) for (const base of [HOME, ROOT]) assert.ok(existsSync(join(base, 'home-assets', r)), 'missing home-assets/' + r);
    for (const [tag] of html.matchAll(/<video\b[^>]*>/g)) assert.ok(/preload="none"/.test(tag) && !/ src=/.test(tag) && /\bmuted\b/.test(tag), tag);
    const eager = (html.match(/<img\b[^>]*>/g) || []).filter((t) => / src=/.test(t) && !/loading="lazy"/.test(t));
    assert.ok(eager.length <= 6, 'only the bar, the badges and the first screen load at once');
    for (const [tag] of html.matchAll(/<img\b[^>]*>/g)) assert.ok(/ alt="/.test(tag), 'alt: ' + tag);
  });

  test(`${lang} homepage: free and Pro without a price, Windows and Android still to come`, () => {
    const words = text(read(lang));
    assert.equal(/[¥￥$€]\s?\d|\d\s?元/.test(words), false);
    assert.match(words, lang === 'zh' ? /Windows 和 Android 版即将推出/ : /Windows and Android/);
  });
}

// The films in the pictures are openly licensed or in the public domain. These seven are left out on purpose (owner).
test('no page names a film the site does not show', () => {
  const pages = readdirSync(HOME, { recursive: true }).filter((p) => p.endsWith('.html'));
  assert.ok(pages.length > 20);
  for (const p of pages) assert.doesNotMatch(readFileSync(join(HOME, p), 'utf8'), /Elephants Dream|Big Buck Bunny|Pepper (?:&amp;|&|and) Carrot|Singularity|Sintel|Tears of Steel/i, p);
});

// The old addresses keep working: / and /en/ move to /nsuve/ and /nsuve/en/ before anything renders, keeping ?lang and #.
for (const [page, to] of [['index.html', '/nsuve/'], ['en/index.html', '/nsuve/en/']]) {
  test(`${page} redirects to ${to} with the query and fragment`, () => {
    const html = readFileSync(join(HOME, page), 'utf8');
    const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
    const moved = [];
    vm.runInNewContext(script, { location: { search: '?lang=en&from=app', hash: '#pricing', replace: (u) => moved.push(u) } });
    assert.deepEqual(moved, [to + '?lang=en&from=app#pricing']);
    assert.ok(html.includes('<meta http-equiv="refresh" content="0; url=' + to + '">'), 'refresh fallback without JavaScript');
    assert.ok(html.includes('<link rel="canonical" href="https://nsurator.com' + to + '">'));
  });
}

// Headings (2026-12-31): Caprasimo in English; in Chinese a subset of Noto Sans CJK SC Bold with only the characters used.
test('every Chinese heading is inside the subset, and only the fonts the pages name ship, each with its licence', () => {
  const have = new Set(readFileSync(join(ROOT, 'src/nsuve/head-chars.txt'), 'utf8'));
  for (const p of readdirSync(HOME, { recursive: true }).filter((f) => f.endsWith('.html'))) {
    const html = readFileSync(join(HOME, p), 'utf8');
    if (!html.includes('<html lang="zh-CN"')) continue;
    for (const [, , inner] of html.matchAll(/<(h[12])\b[^>]*>([\s\S]*?)<\/\1>/g)) {
      const missing = [...new Set(text(inner).replace(/&[a-z]+;|\s/g, ''))].filter((c) => !have.has(c));
      assert.deepEqual(missing, [], p + ': ' + text(inner));
    }
  }
  const fonts = readdirSync(join(HOME, 'home-assets/fonts'));
  assert.deepEqual(fonts.filter((f) => /\.(ttf|otf|woff2?)$/.test(f)).sort(), ['Caprasimo-Regular.ttf', ...fonts.filter((f) => /^Figtree.*\.(ttf|woff2)$/.test(f)), 'NotoSansSC-head.woff2'].sort());
  for (const f of ['Caprasimo-OFL.txt', 'Figtree-OFL.txt', 'NotoSansSC-OFL.txt']) assert.ok(fonts.includes(f), f);
});
