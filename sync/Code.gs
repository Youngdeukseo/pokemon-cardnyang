const SPREADSHEET_ID = '여기에_구글시트_ID_입력';
const TOKEN_PROPERTY = 'CARDNYANG_SYNC_TOKEN';
const INVENTORY_SHEET = '앱 보유수량';
const BUNDLE_SHEET = '앱 판매묶음';

function doGet(e) {
  authorize_(e && e.parameter && e.parameter.token);
  const book = SpreadsheetApp.openById(SPREADSHEET_ID);
  const inventory = readJsonRows_(book, INVENTORY_SHEET);
  const bundles = readJsonRows_(book, BUNDLE_SHEET);
  return json_({ cards: inventory, bundles, updatedAt: new Date().toISOString() });
}

function doPost(e) {
  const body = JSON.parse(e.postData.contents || '{}');
  authorize_(body.token);
  const book = SpreadsheetApp.openById(SPREADSHEET_ID);
  writeJsonRows_(book, INVENTORY_SHEET, body.cards || []);
  writeJsonRows_(book, BUNDLE_SHEET, body.bundles || []);
  return json_({ ok: true, updatedAt: new Date().toISOString() });
}

function authorize_(token) {
  const expected = PropertiesService.getScriptProperties().getProperty(TOKEN_PROPERTY);
  if (!expected || token !== expected) throw new Error('unauthorized');
}

function readJsonRows_(book, name) {
  const sheet = book.getSheetByName(name);
  if (!sheet || sheet.getLastRow() < 2) return [];
  return sheet.getRange(2, 2, sheet.getLastRow() - 1, 1).getValues().flat().filter(Boolean).map(value => JSON.parse(value));
}

function writeJsonRows_(book, name, rows) {
  const sheet = book.getSheetByName(name) || book.insertSheet(name);
  sheet.clearContents();
  sheet.getRange(1, 1, 1, 2).setValues([['저장시각', 'JSON']]);
  if (!rows.length) return;
  const now = new Date().toISOString();
  sheet.getRange(2, 1, rows.length, 2).setValues(rows.map(row => [now, JSON.stringify(row)]));
}

function json_(value) {
  return ContentService.createTextOutput(JSON.stringify(value)).setMimeType(ContentService.MimeType.JSON);
}
