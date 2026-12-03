const SYMBOLS = ["AAPL", "MSFT", "SPY"];
const URL = "https://api.apilayer.net/marketstack/v2/eod/latest";

function updateTracker() {
  const key = PropertiesService.getScriptProperties().getProperty("MARKETSTACK_KEY");
  const cache = CacheService.getScriptCache();
  const cacheKey = "eod_" + SYMBOLS.join(",");
  let body = cache.get(cacheKey);
  if (!body) {
    const res = UrlFetchApp.fetch(
      URL + "?access_key=" + key + "&symbols=" + SYMBOLS.join(","),
      { muteHttpExceptions: true }
    );
    body = res.getContentText();
    if (res.getResponseCode() !== 200) {
      throw new Error("marketstack returned " + res.getResponseCode()); // never log the URL
    }
    cache.put(cacheKey, body, 21600); // 6 hours is the maximum
  }
  const bars = JSON.parse(body).data || [];
  const rows = SYMBOLS.map(function (s) {
    const bar = bars.filter(function (b) { return b.symbol === s; })[0];
    return bar
      ? [s, bar.close, String(bar.date).slice(0, 10), bar.price_currency || ""]
      : [s, "No data", "", ""];
  });
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
  sheet.getRange(1, 1, 1, 4).setValues([["Symbol", "Close", "Date", "Currency"]]);
  sheet.getRange(2, 1, rows.length, 4).setValues(rows);
  sheet.getRange("F1").setValue("Last updated");
  sheet.getRange("G1").setValue(new Date());
}

function installTrigger() {
  ScriptApp.newTrigger("updateTracker").timeBased().everyDays(1).atHour(22).create();
}
