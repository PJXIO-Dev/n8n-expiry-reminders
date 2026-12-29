// Turns the rows of the Excel file into one simple shape, and says what is wrong with a row.
const isDate = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0, 10) === s;

return $input.all().map(({ json: row }, index) => {
  let expires = row['Expiry date'] ?? '';
  // Excel stores a date as the number of days since 30 December 1899.
  if (typeof expires === 'number') expires = new Date(Math.round((expires - 25569) * 86400000)).toISOString().slice(0, 10);
  expires = String(expires).trim().slice(0, 10);
  // A line break inside a cell would break the log, which has one line for each reminder.
  const text = (name) => String(row[name] ?? '').replace(/\s+/g, ' ').trim();
  const clean = { row: index + 2, document: text('Document'), owner: text('Owner'), email: text('Email'), language: text('Language') === 'en' ? 'en' : 'ar', expires };
  clean.problem = !clean.document ? 'no document name' : !/^\S+@\S+\.\S+$/.test(clean.email) ? 'no valid email' : !isDate(expires) ? 'no valid date' : '';
  return { json: clean };
});
