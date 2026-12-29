// One email for the manager: everything that has expired or expires in the next 90 days, soonest first.
const DAY = 86400000;
const today = $now.toFormat('yyyy-MM-dd');
const safe = (text) => String(text).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const rows = $input.all().map((item) => item.json);
const soon = rows
  .filter((r) => !r.problem)
  .map((r) => ({ ...r, days: Math.round((Date.parse(r.expires) - Date.parse(today)) / DAY) }))
  .filter((r) => r.days <= 90)
  .sort((a, b) => a.days - b.days);
const broken = rows.filter((r) => r.problem);

const line = (r) => `<tr><td>${safe(r.document)}</td><td>${safe(r.owner)}</td><td>${r.expires}</td><td>${r.days < 0 ? 'منتهية' : r.days}</td></tr>`;
const table = soon.length
  ? `<table><tr><th>الوثيقة</th><th>المسؤول</th><th>تاريخ الانتهاء</th><th>الأيام المتبقية</th></tr>${soon.map(line).join('')}</table>`
  : '<p>لا توجد وثائق تنتهي خلال 90 يومًا.</p>';
const fix = broken.length ? `<p>صفوف تحتاج إلى تصحيح في القائمة: ${broken.map((r) => r.row).join('، ')}</p>` : '';
return [{ json: { subject: `تقرير الأسبوع: الوثائق التي تنتهي قريبًا (${soon.length})`, html: `<div dir="rtl">${table}${fix}</div>`, count: soon.length } }];
