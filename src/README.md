# 官网可编辑源文件


## 2026-11-09 起：所有页面都由生成脚本出

负责人 11-09：「除了首页，其他的都是之前老旧的了，都没更新，现在帮我都按照最新的项目功能等更新一波…guides 这些网页没支持英文版本，也支持一下」。

- `src/home/` 是唯一的页面源：首页（`nsuve/`、`nsuve/en/`）和子页面都是生成出来的静态页，原样发布到站点根目录。子页面包括：
  - 支持与常见问题、使用条款、开源许可：`support.html` / `en/support.html`；
  - 素材署名：`credits.html` / `en/credits.html`；
  - 中英双语的隐私政策：`privacy.html`，锚点 `#zh-hans` / `#english`；
  - 使用攻略：`guides/`、`guides/en/`，8 篇加首页。
- 生成脚本在 `w16-notes/web-redesign/wp-build/`：
  - 首页用 `build-site.js`；
  - 子页面用 `pages/build-pages.js`，内容在 `pages/content/<页>.<语言>.html`，格式见 `pages/CONTENT-SPEC.md`，截图在 `pages/shots/`，来自设计稿。
  - 改完把 `site-home/` 和 `site-pages/` 一起换进 `src/home/`。
- 2026-11-27 生成源现状：
  - 子页面的生成源跟线上一致。隐私政策已补到 3593af2，重新生成的 24 个子页面跟线上逐字相同。
  - 首页的生成源比线上旧，每种语言约 210 行不同。补齐之前不要拿它重新生成首页，直接改 `src/home/nsuve/` 和根目录那份。
  - 重新生成还要有 `web-redesign/venv`（装 fontTools 和 brotli）和 `wp-build/fonts/src/ZhiyongDatongFont.ttf`，这两样现在都缺。
- 旧地址都保留：`support.html?lang=en&doc=terms#s2`、`#terms`、`#oss`、旧的 `#privacy`（转到隐私政策）、`#guide`（转到使用攻略）；旧攻略的地址不变，`guides/credits.html` 转到 `credits.html`。由 `tests/pages.test.cjs` 检查。
- 下面关于 DC 导出包、`src/support.html`、`src/guides/` 和独立维护 `privacy.html` 的说明是 11-09 以前的做法，留作记录。
## 首页（2026-11-09 起：D 整页）

`src/home/` 是新首页：`nsuve/index.html`（中文，地址 nsurator.com/nsuve/）、`nsuve/en/index.html`（英文）和 `home-assets/`（图片、字体）；根目录的 `index.html` 和 `en/index.html` 只做跳转，带着查询参数和 `#` 跳到 `/nsuve/` 和 `/nsuve/en/`（2026-11-09 负责人：「域名地址改成 nsurator.com/nsuve，并且把这个作为首页」）。它们是生成出来的静态页，不再走 DC 导出包：

- 设计源在读稿第二册「官网」页的 D 整页（第四版），生成脚本在 `w16-notes/web-redesign/wp-build/`（`build.js` 拼 1440 × 900 桌面稿，`build-site.js` 出官网页）。改首页先改那边的 `sections/`，再跑 `node build-site.js`，把 `site-home/` 整个换进 `src/home/`。
- 一个文件同时带桌面稿和单栏版式（2026-11-10 起）：窗口宽 ≥ 1280 用桌面稿，按 `min(宽 / 1440, max(高 / 900, 0.9), 1.5)` 缩放，不再随窗口高度缩小，矮窗口在区块内滚动；底色、海报墙、撕边通到窗口两侧，只有内容居中。更窄的窗口用单栏，700 以上是平板版式（两栏、网格），940–1279 首屏左右分栏。两套版式的图片都是懒加载，隐藏的那套不下载。
- 语言：`?lang=zh|en` 优先，其次是和支持页、署名页共用的 `nsurator-site-lang` 记忆，都没有就用本页语言；和本页不同时在首帧前跳到 `/nsuve/` 或 `/nsuve/en/`，保留查询参数和 `#`。旧链接 `/?lang=en`、`index.html?lang=en` 都照常可用。
- 字体自带（`home-assets/fonts/`，Caprasimo 与 Figtree，均为 SIL OFL，许可文本在同一目录），不连 Google Fonts，中国站也能显示。
- 粗体中文（2026-11-10）：Caprasimo 没有中文，中文页把所有 Caprasimo 字体栈接上 `ZhiyongDatong`，随页带一份智勇大同体子集（`ZhiyongDatong-<哈希>.woff2`，只含页面里用到的字，SIL OFL 1.1，许可文本在同目录）。需要和大号 Caprasimo 一样重的中文（格式云等）用 `zh-brush` 类，和标题一样画成内嵌 SVG。
- 标题字体（2026-11-09 负责人定）：英文页标题用 851 GBai 马克笔体（`851GBaiMarker-latin.woff2`，只含基本拉丁字母，空格和标点收窄过，说明在同目录的 NOTICE）。中文页标题用斯科墨韵榜书，它的免费商用不含网页嵌入，所以不放字体文件：生成脚本把标题里的每个中文字画成内嵌 SVG，原文留给读屏和搜索。字体原件放在生成脚本那边的 `fonts/src/`，没有它时中文标题保持苹方。
- `node --test tests/*.test.cjs` 里的 `home.test.cjs` 检查语言跳转、版式选择、链接和资源。

以下是支持页和署名页（仍为 DC 导出）的说明；旧首页的 DC 源文件已删除，它用过的 `assets/` 文件暂时保留。

`support.html`（及已删除的旧首页）从既有导出包提取，资源改用本地文件并在第一个运行时脚本前加入 `window.__resources` 映射。首页采用 2026-09-29 的双语设计稿，支持页沿用原有内容与深链；`credits.html` 列出截图素材的作者、来源与许可。日常修改这三个源文件及 `motion.js`，无需编辑巨大的 base64 导出包。

```sh
python3 scripts/build-site.py --check
python3 scripts/build-site.py --out /absolute/path/to/site-output
python3 -m http.server 8080 --directory /absolute/path/to/site-output
```

在浏览器打开 `http://localhost:8080/`。资源使用 `/assets/` 根路径，需要从站点根部署和预览；不能直接双击 HTML，也不适用于未配置根路径的子目录部署。

`../assets/` 按解码后原始内容的完整 SHA-256 命名，同内容只保留一份；`asset-manifest.json` 记录来源 UUID、外部模块映射、大小和校验值。构建会验证资源存在及哈希，输出三页、资源和 `build-report.json`，报告原包大小、共享资源收益及 gzip 估算；不会读取、复制或覆盖独立维护的隐私页、CNAME 或服务器配置。输出目录复用时不会删除其他文件，正式发布宜选空目录并明确合并独立页面。

原始导入命令为 `python3 scripts/build-site.py --extract-bundles --out /absolute/path/to/site-output`，已有 `src` 时会拒绝再次导入，防止覆盖后续编辑。

Apple 下载徽章与 TMDB 标志直接采用官方 SVG，来源记录在资源清单。开放影片逐图署名位于 `credits.html`；不包含未使用的 Agent 327 素材。首页图片仅展示，中英文截图随页面语言切换，播放器共用一张示意画面，播放诊断沿用原先的双语素材与裁切高度。

可选的 `src/motion.js` 由源码维护者编辑。在页面需要的位置加入 `<script src="__SITE_MOTION__"></script>`，构建会以其内容哈希生成输出 `assets/*.js` 并仅在输出 HTML 中替换占位地址；不会重写源 HTML 或 JavaScript。两页引用同一份输出资源。无占位引用时不额外打包该脚本。

运行方式：首个内联脚本提供本地资源映射，原 DC runtime 据此加载本地 React / ReactDOM 并渲染 `x-dc` 与 `text/x-dc`；不再需要导出包的 gzip 解压、Blob URL 或整页替换 loader。当前页面没有 `x-import`，因此不需要 `__resourceBlobs` 或 Babel CDN。仍需 JavaScript；原 runtime 使用 `new Function`，部署时若配置 CSP，应按实际运行方式检查兼容性。此拆包不修改运行时安全策略。

动画可访问性回归检查使用 Node.js 内置测试工具，无需安装依赖：`node --test tests/motion.test.cjs`。检查减少动态效果、重复进入及标签隐藏时的取消行为；浏览器的实际渲染仍需预览确认。

首页通过稳定容器上的 `data-reveal` 接入动效：首屏标题及介绍错开入场，主截图和播放器轻微缩放并上移，七个功能区保持整块图文共同进入，诊断面板单独渐显。手机缩短位移；元素只播放一次，语言切换不会重放整个页面，FAQ 使用可逆展开过渡。所有内容默认可见，系统减少动态效果或切到后台时取消动画。导航使用 `data-section-link` 跟随章节高亮，滚动期间不运行逐帧 JavaScript 循环。

App 深链可用 `?lang=zh` / `?lang=en` 显式选择官网语言，例如
`support.html?lang=en#guide`、`support.html?lang=zh#privacy` 和
`support.html?lang=zh#oss`。语言参数优先于浏览器记忆，且在首次渲染前解析；
没有有效参数时沿用已保存的中英文选择，再回退到页面默认语言。
手动切换会同步当前网址和浏览器记忆，刷新及站内跳转保留语言。
`node --test tests/*.test.cjs` 同时检查语言优先级、存储不可用、标签导航及动画。

支持文档通过 `doc` 参数保留所属页面，章节仍使用原生锚点，例如
`support.html?lang=en&doc=guide#s2`。旧的 `#guide` / `#terms` / `#oss`
链接继续有效，载入时补齐文档参数；目录链接、刷新和前进后退使用同一套路由。
首页、支持页和署名页监听历史与页面恢复事件，同步正文、标题及语言选择。

隐私政策以根目录独立维护的 `privacy.html` 为唯一正文。首页和支持页直接链接
`privacy.html?lang=zh#zh-hans` 或 `privacy.html?lang=en#english`；旧的
`support.html#privacy` 以及 `doc=privacy` 链接按语言转到该页。支持页不再保留
另一份政策。常规构建仍不复制此文件；发布时须单独核对两站的正式政策版本，
避免把工作区中尚未提交的政策改动混入发布。

## 图文攻略中心（2026-09-30）

- 编辑 `src/guides/`：8 个静态页面（首页、6 篇攻略、素材署名），以及自带的样式、脚本、字体与 17 张 App 截图。
- 同一条 `scripts/build-site.py` 命令校验攻略内链、锚点与本地资源，并将其输出到 `guides/`。不依赖桌面交付目录。
- `/guides/` 在中国站与国际站使用相同的中文内容；英文导航注明 `Guides (Chinese)`。攻略返回官网与支持页的链接保持当前域名。
- 图片仅展示，不设点击放大。保留 `guides/credits.html`、`assets/film-credits.json` 与授权证据图片。
- 发布时把构建输出的 `guides/` 同步到仓库根目录（GitHub Pages）和中国站静态目录；中国站先安装完整攻略目录，再替换首页与支持页入口。
- `privacy.html` 仍独立维护，不得用工作树中的未提交版本覆盖线上政策。
