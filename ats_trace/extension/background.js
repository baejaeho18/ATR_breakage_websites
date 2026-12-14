// Extension-only signals: chrome.webRequest (observational, MV3) and
// webNavigation. Kept in memory; the crawler reads self.__atsNet and clears it.
// A deployed extension would key this by tab and ship it to the patch service.
self.__atsNet = [];
const keep = (ev, d, extra) => {
  if (self.__atsNet.length > 50000) return;
  self.__atsNet.push({
    ev, t: Math.round(d.timeStamp * 10) / 10, id: d.requestId, url: d.url && d.url.slice(0, 500),
    type: d.type, tab: d.tabId, frame: d.frameId, parent_frame: d.parentFrameId,
    initiator: d.initiator, doc: d.documentId, frame_type: d.frameType, ...extra,
  });
};
const filter = { urls: ['<all_urls>'] };
chrome.webRequest.onBeforeRequest.addListener((d) => keep('req', d, { method: d.method }), filter);
chrome.webRequest.onResponseStarted.addListener((d) => keep('resp', d, { status: d.statusCode, ip: d.ip, cached: d.fromCache }), filter);
chrome.webRequest.onCompleted.addListener((d) => keep('done', d, { status: d.statusCode }), filter);
chrome.webRequest.onErrorOccurred.addListener((d) => keep('fail', d, { error: d.error }), filter);
chrome.webNavigation.onCommitted.addListener((d) => keep('nav_commit', d, { transition: d.transitionType }));
chrome.webNavigation.onCreatedNavigationTarget.addListener((d) => keep('nav_target', d, { source_frame: d.sourceFrameId }));
