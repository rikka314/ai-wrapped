const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const read = file => fs.readFileSync(path.join(__dirname, file))
const config = require('./project.config.json')
const app = require('./src/app.json')
const home = require('./src/site.js')
const route = 'pages/index/index'

assert.equal(config.miniprogramRoot, 'src/')
assert.equal(config.setting.urlCheck, true)
assert.deepEqual(app.pages, [route])
assert.deepEqual(require('./src/' + app.sitemapLocation).rules, [{ action: 'allow', page: route }])
const url = new URL(home)
assert.equal(url.protocol, 'https:')
assert.equal(url.origin + url.pathname, home)
assert.equal(read('src/' + route + '.wxml').toString().trim(),
  '<web-view src="{{home}}" binderror="onLoadError"></web-view>')

let page, modal, copied
global.App = options => assert.deepEqual(options, {})
global.Page = options => { page = options }
global.wx = {
  showModal(options) { modal = options },
  setClipboardData({ data }) { copied = data }
}
require('./src/app.js')
require('./src/' + route + '.js')
assert.deepEqual(page.data, { home })
assert.equal(page.onLoad, undefined)

const privateUrl = 'https://example.invalid/?private=do-not-share'
const event = { webViewUrl: privateUrl, detail: { src: privateUrl } }
const cover = read('src/cover.png')
assert.equal(cover.toString('hex', 0, 8), '89504e470d0a1a0a')
assert.equal(cover.readUInt32BE(16) * 4, cover.readUInt32BE(20) * 5)
const card = { title: '这一年，你问了什么？ · AI Wrapped', imageUrl: '/cover.png' }
assert.deepEqual(page.onShareAppMessage(event), { ...card, path: '/' + route })
assert.deepEqual(page.onShareTimeline(event), { ...card, query: '' })
assert.deepEqual(page.onAddToFavorites(event), { ...card, query: '' })

page.onLoadError(event)
assert.ok(!JSON.stringify(modal).includes(privateUrl))
modal.success({ confirm: false })
assert.equal(copied, undefined)
modal.success({ confirm: true })
assert.equal(copied, home)
console.log('单页入口、公开封面、转发、收藏和加载失败提示通过本地检查。')
