const SPREADSHEET_ID = '여기에_구글시트_ID_입력';
const TOKEN_PROPERTY = 'CARDNYANG_SYNC_TOKEN';
const INVENTORY_SHEET = '앱 보유수량';
const BUNDLE_SHEET = '앱 판매묶음';
const GITHUB_REPOSITORY = 'Youngdeukseo/pokemon-cardnyang';
const GITHUB_WORKFLOW = 'collect.yml';

function authorizeExternalRequest() {
  UrlFetchApp.fetch('https://api.github.com', { muteHttpExceptions: true });
}

function doGet(e) {
  if (e && e.parameter && e.parameter.action === 'price_status') return priceStatus_(e.parameter.token, e.parameter.runId, e.parameter.callback);
  authorize_(e && e.parameter && e.parameter.token);
  const book = SpreadsheetApp.openById(SPREADSHEET_ID);
  const inventory = readJsonRows_(book, INVENTORY_SHEET);
  const bundles = readJsonRows_(book, BUNDLE_SHEET);
  return json_({ cards: inventory, bundles, updatedAt: new Date().toISOString() });
}

function doPost(e) {
  const body = JSON.parse(e.postData.contents || '{}');
  if (body.action === 'price_update') return startPriceUpdate_(body.token);
  authorize_(body.token);
  const book = SpreadsheetApp.openById(SPREADSHEET_ID);
  writeJsonRows_(book, INVENTORY_SHEET, body.cards || []);
  writeJsonRows_(book, BUNDLE_SHEET, body.bundles || []);
  return json_({ ok: true, updatedAt: new Date().toISOString() });
}

function startPriceUpdate_(token) {
  authorize_(token);
  const githubToken = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!githubToken) return json_({ ok: false, error: 'GITHUB_TOKEN 설정이 없습니다.' });
  const response = UrlFetchApp.fetch('https://api.github.com/repos/' + GITHUB_REPOSITORY + '/actions/workflows/' + GITHUB_WORKFLOW + '/dispatches', {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + githubToken, Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ ref: 'master' }),
    muteHttpExceptions: true
  });
  if (response.getResponseCode() < 200 || response.getResponseCode() >= 300) return json_({ ok: false, error: 'GitHub Actions 실행 요청 실패' });
  PropertiesService.getScriptProperties().setProperty('CARDNYANG_LAST_UPDATE_REQUEST', String(Date.now()));
  return json_({ ok: true, status: 'started', requestedAt: Date.now() });
}

function priceStatus_(token, runId, callback) {
  authorize_(token);
  const githubToken = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!githubToken) return json_({ ok: false, error: 'GITHUB_TOKEN 설정이 없습니다.' }, callback);
  let url = 'https://api.github.com/repos/' + GITHUB_REPOSITORY + '/actions/runs?event=workflow_dispatch&per_page=5';
  if (runId) url = 'https://api.github.com/repos/' + GITHUB_REPOSITORY + '/actions/runs/' + encodeURIComponent(runId);
  const response = UrlFetchApp.fetch(url, { headers: { Authorization: 'Bearer ' + githubToken, Accept: 'application/vnd.github+json' }, muteHttpExceptions: true });
  if (response.getResponseCode() < 200 || response.getResponseCode() >= 300) return json_({ ok: false, error: 'GitHub Actions 상태 확인 실패' }, callback);
  const data = JSON.parse(response.getContentText());
  const requestedAt = Number(PropertiesService.getScriptProperties().getProperty('CARDNYANG_LAST_UPDATE_REQUEST') || 0);
  const run = runId ? data : ((data.workflow_runs || []).find(item => new Date(item.created_at).getTime() >= requestedAt - 5000) || (data.workflow_runs || [])[0]);
  return json_({ ok: true, status: run ? run.status : 'queued', conclusion: run ? run.conclusion : null, runId: run ? run.id : null, url: run ? run.html_url : null }, callback);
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

function json_(value, callback) {
  const text = JSON.stringify(value);
  if (callback && /^[A-Za-z_$][\w$]*$/.test(callback)) return ContentService.createTextOutput(callback + '(' + text + ');').setMimeType(ContentService.MimeType.JAVASCRIPT);
  return ContentService.createTextOutput(text).setMimeType(ContentService.MimeType.JSON);
}
