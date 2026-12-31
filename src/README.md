# 官网源文件（2026-12-31 重做）

所有页面都是生成出来的静态页，同一份写到两处：`src/home/`（检查和测试用）和仓库根目录（GitHub Pages 从 `main` 发布）。不要直接改生成的 HTML。

## 改哪里

| 要改 | 文件 |
| --- | --- |
| 首页文字（中、英） | `src/nsuve/copy.json` |
| 首页结构、样式、动作 | `src/nsuve/page.html`、`style.css`、`app.js` |
| 子页文字 | `src/pages/<页>.<语言>.html`，第一行是标题和描述，下面是正文 |
| 子页样式 | `src/pages/style.css` |
| 全站共用：字体、颜色、顶栏、页脚 | `src/shared/base.css`、`footer.html` |
| 图片、录屏 | `home-assets/n27/`（首页、子页头图）、`guides/assets/shots/`（攻略截图，`.jpg` 中文、`.en.jpg` 英文） |

子页：支持（含使用条款、开源许可）、素材署名、隐私政策、攻略首页和 8 篇攻略。隐私政策只有 `privacy.zh.html` 一份，中英文都在里面。

## 生成和检查

```sh
python3 scripts/build-home.py
python3 scripts/build-pages.py
node --test tests/home.test.cjs tests/pages.test.cjs
python3 scripts/build-site.py --check
```

两个生成脚本加 `--check` 只比对，不写。新加的图要同时放进 `src/home/` 下同样的位置。

## 约定

- 语言：`?lang=zh|en` 优先，其次是 `localStorage` 里的 `nsurator-site-lang`，都没有就用本页语言。
- 旧地址都保留：`/` 和 `/en/` 跳到 `/nsuve/`、`/nsuve/en/`；`support.html?lang=en&doc=terms#s2`、`#terms`、`#oss`、`#privacy`、`#guide`；攻略地址不变。
- 不写价格数字。
- 影片画面只用开放授权或已过版权期的，出处写在素材署名页。不用这七部：Elephants Dream、Big Buck Bunny、Pepper & Carrot、Spring、Singularity、Sintel、Tears of Steel。
- 字体都随站点带：Figtree（正文）、Caprasimo（英文标题）、Noto Sans CJK SC Bold 的子集（中文标题），许可文本在同一目录。

## 中文标题用了新字

子集只含标题里出现的字。测试报缺字时，把字补进 `src/nsuve/head-chars.txt`，再重做（需要 fonttools 和 brotli，原字体是 Noto Sans CJK SC Bold 2.004）：

```sh
pyftsubset NotoSansCJKsc-Bold.otf --text-file=src/nsuve/head-chars.txt --flavor=woff2 --layout-features='kern,palt,halt' --output-file=home-assets/fonts/NotoSansSC-head.woff2
```

重做后复制一份到 `src/home/home-assets/fonts/`。

## 其他

- `privacy.html` 和 `support.html` 是 App 里直接打开的地址，改动前先核对正式文本。
- 中国站（www.nsurator.com.cn）由负责人自己部署。
- `assets/`、`src/asset-manifest.json`、`src/motion.js` 是 2026-11 以前的旧首页留下的，新页面不用。
