// Adds the rows that feed.py saves in a Drive folder to this sheet. It only reads that folder.
// Rows already in the sheet are never changed, so sorting and editing are safe.
const TAB = 'Photo names';
const OLD_FILE = 7; // position of old_file in a row, counted from 0

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Photo names')
    .addItem('Start automatic updates', 'start')
    .addItem('Update now', 'pull')
    .addItem('Stop automatic updates', 'stop')
    .addToUi();
}

function start() {
  stop();
  ScriptApp.newTrigger('pull').timeBased().everyMinutes(10).create();
  pull();
  SpreadsheetApp.getActive().toast('New rows will be added every 10 minutes.');
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => {
    if (t.getHandlerFunction() === 'pull') ScriptApp.deleteTrigger(t);
  });
}

function pull() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const props = PropertiesService.getScriptProperties();
    const folder = DriveApp.getFolderById(FEED_FOLDER_ID);
    const book = SpreadsheetApp.getActive();
    let sheet = book.getSheetByName(TAB);
    let have = null;
    const until = Date.now() + 4 * 60 * 1000;
    while (Date.now() < until) {
      const part = Number(props.getProperty('next') || 1);
      const files = folder.getFilesByName('part-' + String(part).padStart(5, '0') + '.json');
      if (!files.hasNext()) break;
      const data = JSON.parse(files.next().getBlob().getDataAsString('UTF-8'));
      if (!sheet) {
        sheet = book.insertSheet(TAB, 0);
        sheet.getRange(1, 1, 1, data.header.length).setValues([data.header]).setFontWeight('bold');
        sheet.setFrozenRows(1);
      }
      if (!have) {
        const n = sheet.getLastRow() - 1;
        have = new Set(n > 0 ? sheet.getRange(2, OLD_FILE + 1, n, 1).getValues().map(r => String(r[0])) : []);
      }
      const rows = data.rows.filter(r => !have.has(r[OLD_FILE])).map(cells);
      if (rows.length) {
        const first = sheet.getLastRow() + 1;
        const missing = first + rows.length - 1 - sheet.getMaxRows();
        if (missing > 0) sheet.insertRowsAfter(sheet.getMaxRows(), missing);
        const width = data.header.length;
        // Plain text keeps 2003-06 and names starting with = exactly as they are.
        sheet.getRange(first, 2, rows.length, width - 1).setNumberFormat('@').setValues(rows.map(r => r.slice(1)));
        sheet.getRange(first, 1, rows.length, 1).setValues(rows.map(r => [r[0]]));
        SpreadsheetApp.flush();
        data.rows.forEach(r => have.add(r[OLD_FILE]));
      }
      props.setProperty('next', String(part + 1));
    }
  } finally {
    lock.releaseLock();
  }
}

function cells(row) {
  const id = /^[A-Za-z0-9_-]+$/.test(row[0]) ? row[0] : '';
  return [id ? '=HYPERLINK("https://drive.google.com/file/d/' + id + '/view","open")' : '', ...row.slice(1)];
}
