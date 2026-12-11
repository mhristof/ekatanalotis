importScripts("data.js");

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "lookup") {
    lookup(message.store, message.code).then(
      (result) => sendResponse({ result }),
      (error) => sendResponse({ error: String(error) }),
    );

    // the answer is sent asynchronously
    return true;
  }

  // the product's page in a store: "url" answers it, "open" also opens it
  // in a tab next to the page's
  if (message.type === "url" || message.type === "open") {
    productUrl(message.store, message.code).then(
      (url) => {
        if (url && message.type === "open") {
          chrome.tabs.create({ url, index: sender.tab.index + 1, openerTabId: sender.tab.id });
        }

        sendResponse({ result: url });
      },
      (error) => sendResponse({ error: String(error) }),
    );

    return true;
  }

  if (message.type === "cart") {
    cart(message.store, message.items).then(
      (result) => sendResponse({ result }),
      (error) => sendResponse({ error: String(error) }),
    );

    return true;
  }
});
