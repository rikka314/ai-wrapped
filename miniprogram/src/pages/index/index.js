const home = require('../../site.js')

// 分享时使用打包好的公开封面。不要传递当前网页地址、页面截图或启动参数。
const title = '这一年，你问了什么？ · AI Wrapped'
const imageUrl = '/cover.png'

Page({
  data: { home },

  onLoadError() {
    wx.showModal({
      title: '网页暂时打不开',
      content: '可以复制年报网站地址，稍后在浏览器中打开。',
      confirmText: '复制网址',
      cancelText: '关闭',
      success(result) {
        if (result.confirm) wx.setClipboardData({ data: home })
      }
    })
  },

  onShareAppMessage() {
    return { title, imageUrl, path: '/pages/index/index' }
  },

  onShareTimeline() {
    return { title, imageUrl, query: '' }
  },

  onAddToFavorites() {
    return { title, imageUrl, query: '' }
  }
})
