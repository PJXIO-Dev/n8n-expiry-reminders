// Decides who gets a reminder today, and writes the message.
// A document is reminded about once at each step: 30 days before, 7 days before, and after it expires.
const DAY = 86400000;
const today = $now.toFormat('yyyy-MM-dd');
const steps = String($('Settings').first().json.remindDaysBefore).split(',').map(Number).sort((a, b) => a - b);
const sent = new Set(String($input.first()?.json?.data ?? '').split('\n').filter(Boolean));

const safe = (text) => String(text).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function arabicDays(n) {
  if (n === 1) return 'يوم واحد';
  if (n === 2) return 'يومين';
  return n <= 10 ? `${n} أيام` : `${n} يومًا`;
}

function sentence(doc, days, language) {
  if (language === 'en') {
    const count = `${Math.abs(days)} day${Math.abs(days) === 1 ? '' : 's'}`;
    if (days < 0) return `${doc} expired ${count} ago`;
    return days === 0 ? `${doc} expires today` : `${doc} expires in ${count}`;
  }
  if (days < 0) return `انتهت صلاحية ${doc} قبل ${arabicDays(-days)}`;
  return days === 0 ? `تنتهي صلاحية ${doc} اليوم` : `تنتهي صلاحية ${doc} بعد ${arabicDays(days)}`;
}

const reminders = [];
for (const { json: row } of $('Row is complete?').all()) {
  const days = Math.round((Date.parse(row.expires) - Date.parse(today)) / DAY);
  // The smallest step that was reached. If the computer was off for a day, the reminder goes out the next day.
  const step = days < 0 ? 'expired' : steps.find((s) => days <= s);
  if (step === undefined) continue;
  const key = [row.document, row.email, row.expires, step].join(' | ');
  if (sent.has(key)) continue;

  const english = row.language === 'en';
  const subject = sentence(row.document, days, row.language);
  const lines = english
    ? [`Hello ${row.owner},`, `${subject}.`, `Expiry date: ${row.expires}`, 'Please renew it, then change the date in the list.']
    : [`مرحبًا ${row.owner}،`, `${subject}.`, `تاريخ الانتهاء: ${row.expires}`, 'نرجو تجديد الوثيقة، ثم تعديل تاريخها في القائمة.'];
  const html = `<div dir="${english ? 'ltr' : 'rtl'}">${lines.map((l) => `<p>${safe(l)}</p>`).join('')}</div>`;
  reminders.push({ json: { to: row.email, subject, html, key, days, document: row.document, owner: row.owner } });
}
return reminders;
