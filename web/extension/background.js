import { choose, fromImage, crop } from './capture.mjs'

const msg = (key) => chrome.i18n.getMessage(key)
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: 'image', title: msg('image'), contexts: ['image'] })
    chrome.contextMenus.create({
      id: 'area',
      title: msg('area'),
      contexts: ['page', 'selection', 'image'],
    })
    chrome.contextMenus.create({ id: 'open', title: msg('open'), contexts: ['action'] })
  })
})

// Hand off the picture once, to a local workbench. Never place pixels in the URL,
// a page-visible message, browser sync or storage.
const jobs = new Map()
async function openJob(data) {
  const id = crypto.randomUUID()
  jobs.set(id, data)
  setTimeout(() => jobs.delete(id), 30000)
  await chrome.tabs.create({ url: chrome.runtime.getURL('index.html#' + id) })
}
chrome.runtime.onMessage.addListener((request, sender, reply) => {
  if (
    sender.id !== chrome.runtime.id ||
    !sender.url?.startsWith(chrome.runtime.getURL('index.html')) ||
    !request?.job
  )
    return
  const item = jobs.get(request.job)
  jobs.delete(request.job)
  reply(item || { error: 'captureError' })
})
async function read(tab, src) {
  try {
    if (!tab?.id || !/^https?:/.test(tab.url)) throw Error('protected')
    const target = { tabId: tab.id }
    let selected
    if (src) {
      const [res] = await chrome.scripting.executeScript({ target, func: fromImage, args: [src] })
      selected = res.result
      if (selected?.data) return await openJob({ data: selected.data })
    }
    if (!selected) {
      const [res] = await chrome.scripting.executeScript({ target, func: choose, args: [msg('drag')] })
      selected = res.result
    }
    if (!selected) return
    const stillActive = async () => {
      const [active] = await chrome.tabs.query({ active: true, windowId: tab.windowId })
      if (active?.id !== tab.id || active.url !== tab.url) throw Error('changed')
    }
    await stillActive()
    const frame = await chrome.tabs.captureVisibleTab(tab.windowId, { format: 'png' })
    await stillActive()
    await openJob({ data: await crop(frame, selected) })
  } catch {
    await openJob({ error: 'captureError' })
  }
}
chrome.action.onClicked.addListener((tab) => read(tab))
chrome.commands.onCommand.addListener((command, tab) => {
  if (command === 'select-area' && tab) return read(tab)
})
chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === 'open') return chrome.tabs.create({ url: chrome.runtime.getURL('index.html') })
  return read(tab, info.menuItemId === 'image' ? info.srcUrl : null)
})
