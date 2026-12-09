# 黄永个人主页

纯静态个人主页，展示个人信息、证书与获奖、科研经历与项目作品。

- 技术路线：原生 HTML5 + CSS3 + ES6，无框架、无构建、无外部 CDN
- 托管：GitHub → Cloudflare Pages（框架预设 `None`，构建命令留空，输出目录 `site`）

## 目录结构

```
site/                     站点根目录（发布内容）
  index.html              首页（头像、关于我、板块入口）
  certs.html              证书与获奖
  research.html           科研经历
  projects.html           项目与作品
  contact.html            联系
  css/style.css           样式与动效
  js/main.js              证书数据、渐显动画、页面切换与交互
  assets/avatar.jpg       头像
  assets/certs/           证书缩略图（640×480，WebP）
  assets/certs/full/      证书大图（最长边 1600，WebP）
docs/                     项目书等内部文档（仅本地保留，不进仓库）
```

## 动效约定

- 入场：首页有一次性遮罩淡出，其余页面整体淡入。
- 渐显：元素加 `data-reveal`，进入视口时上浮淡入；`data-delay="毫秒"` 控制先后。
- 切换：站内链接点击后淡出再跳转。
- 以上动效在系统开启“减少动态效果”时全部关闭。

修改导航或页脚时需要同步五个页面文件。

## 本地预览

```bash
python -m http.server 8765 -d site
```

浏览器打开 <http://127.0.0.1:8765/>。

## 新增证书

1. 证书图片先做脱敏：身份证号、证书编号、二维码等一律遮挡。
2. 导出两张 WebP：缩略图放入 `site/assets/certs/`，大图放入 `site/assets/certs/full/`，文件名保持一致。
3. 在 `site/js/main.js` 顶部的 `CERTS` 数组中追加一条记录。

## 隐私红线

以下内容不得提交到本仓库：身份证照片、手机号、学号、未脱敏证书原件、家庭情况说明、
助学金申请材料、各类账号恢复码，以及任何未获授权的第三方资料。
