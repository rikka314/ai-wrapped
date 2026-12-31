# AI Wrapped · 微信小程序

默认海报直接打开网页，无需小程序账号。可选的小程序工程启动后直接显示[年报网站](https://rikka314.github.io/ai-wrapped/)。唯一页面为 `pages/index/index`。小程序忽略扫码参数，不接收网页消息，不读取聊天记录。微信转发使用固定的公共封面和首页。

### 准备站点

先确认账号具备 [web-view 使用资格](https://developers.weixin.qq.com/miniprogram/dev/component/web-view.html)。微信文档注明个人类型小程序暂不支持此组件。GitHub Pages 仅作默认网页地址，无法保证通过微信后台校验。

若需更换域名，在仓库根目录运行[微信构建脚本](../web/wechat.py)。将示例地址换成自己的 HTTPS 站点根地址，第二个参数指向仓库外的新目录。脚本只生成独立副本，需 Python 3、qrcode、Node.js、Playwright 和 Chrome。

```sh
python3 -B web/wechat.py https://your.example.com/ ../wechat-build
```

只将新目录下的 `docs/` 内容部署到该地址，重新分发 `docs/media/share.png`。新目录内的 `miniprogram/` 和 Skill 也已同步改用该地址。小程序的固定首页在 `src/site.js`。在微信后台添加业务域名并按提示完成校验。站内跳转的其他域名也须符合微信要求。

### 导入与发布

1. 用微信开发者工具导入 `miniprogram/` 目录。公开配置中的 `touristappid` 仅为占位值。在本机 `project.private.config.json` 填入自己的 AppID，例如 `{"appid":"在此填写微信小程序的 AppID"}`。此文件已加入忽略列表。客户端无需填写 AppSecret。参阅[项目配置](https://developers.weixin.qq.com/miniprogram/dev/devtools/projectconfig.html)。
2. 在此目录运行 `node verify.cjs` 检查入口、分享数据及加载失败提示。保持域名校验开启，用真机预览平台选择、复制指令、粘贴 JSON 生成年报和微信转发。提交审核并发布小程序。
3. 在「开发管理 → 开发设置 → 扫普通链接二维码打开小程序」添加海报二维码对应的网址规则。按[微信文档第 5.1 节](https://developers.weixin.qq.com/miniprogram/introduction/qrcode.html)，规则域名还须通过 ICP 备案验证。按提示放置归属校验文件，将页面设为 `pages/index/index`，用海报上的完整链接测试，再发布规则。规则生效前，普通用户扫码仍打开网页。
