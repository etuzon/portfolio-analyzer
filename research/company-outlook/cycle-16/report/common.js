const $ = selector => document.querySelector(selector);
const main = $('#main');
const state = {
  he: new URLSearchParams(location.search).get('lang') === 'he',
  horizon: 'future', metric: 'accuracy', method: 'v7',
  query: '', result: 'all', year: 'all', page: 0,
};
const t = (en, he) => state.he ? he : en;
const esc = x => String(x).replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));
const num = x => `<bdi dir="ltr">${x}</bdi>`;
const valid = x => typeof x === 'number' && Number.isFinite(x);
const count = x => valid(x) ? x.toLocaleString('en-US') : '—';
const pct = (n, total) => {
  if (!valid(n) || !valid(total) || !total) return '—';
  const v = n * 100 / total;
  return num(v < 75 && v.toFixed(1) === '75.0' ? '&lt;75%' : v.toFixed(1) + '%');
};
const frac = (n, d) => num(`${count(n)} / ${count(d)}`);
const sign = x => valid(x) ? (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(2) : '—';
const pp = x => valid(x) ? num(sign(x)) : '—';
const interval = (m, signed = false) => {
  if (!valid(m.lo) || !valid(m.hi)) return '—';
  const f = x => signed ? sign(x) : x.toFixed(2) + '%';
  return num(`[${f(m.lo)}, ${f(m.hi)}]`);
};
const link = (url, label) => url ? `<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${label}<span aria-hidden="true" class="source-arrow">↗</span></a>` : '';
const refs = (...urls) => `<div class="refs">${urls.filter(Boolean).join('')}</div>`;
const methodNames = () => ({
  v7: t('Experimental v7','גרסה ניסיונית v7'), v6: t('Annual v6','גרסה שנתית v6'),
  q3: t('Latest quarter (Q3)','הרבעון האחרון (שלישי)'), nine: t('First nine months','תשעת החודשים הראשונים'),
  persistence: t('Prior year','השנה הקודמת'), neutral: t('Always neutral','תמיד ניטרלי'), mode: t('Historical mode','השכיח ההיסטורי')
});
const horizonNames = () => ({
  q1: t('Next quarter','הרבעון הבא'), current: t('Current year','השנה הנוכחית'),
  future: t('Next full year','השנה הבאה'), long: t('Second full year','השנה השנייה')
});
const pages = () => ({
  overview: t('Results','תוצאות'), compare: t('Benchmarks','השוואה'),
  factors: t('Factors','גורמים'), cases: t('Predictions','תחזיות'),
  israel: t('Israel','ישראל'), methods: t('Method & risks','שיטות וסיכונים')
});
const choice = (obj, key) => Object.entries(obj).map(([id,label]) =>
  `<option value="${esc(id)}"${String(key) === id ? ' selected' : ''}>${esc(label)}</option>`).join('');
const select = (id, label, obj) => `<label>${label}<select id="${id}">${choice(obj,state[id])}</select></label>`;
const buttons = (key, label, options) => `<div class="toggle" role="group" aria-label="${label}">
  ${Object.entries(options).map(([id, str]) =>
    `<button data-${key}="${id}" aria-pressed="${state[key] === id}">${esc(str)}</button>`).join('')}
</div>`;
const horizon = () => data.horizons.find(h => h.id === state.horizon);
const model = (h, id) => h.methods.find(m => m.id === id);
const periods = () => buttons('horizon', t('Target period','תקופת היעד'), horizonNames());
const targetYear = h => ({q1:1,current:0,future:1,long:2})[h];
const period = (h,y) => (h === 'q1' ? t('Q1 ','רבעון ראשון ') : '') + (Number(y) + targetYear(h));
const periodDetail = h => ({
  q1: t('January to March of the next year is the first quarter entirely after the December cutoff.','ינואר עד מרץ בשנה הבאה הם הרבעון המלא הראשון אחרי מועד התחזית בדצמבר.'),
  current: t('The first nine months are already reported by December. This estimate uses part of the outcome.','עד דצמבר כבר פורסמו נתוני תשעת החודשים הראשונים. חלק מהתוצאה השנתית כבר ידוע.'),
  future: t('All twelve months lie ahead of the December cutoff.','כל חודשי שנת היעד חלים אחרי מועד התחזית בדצמבר.'),
  long: t('The second full year is compared with the first. Both years lie ahead. Only the final year is graded.','משווים את השנה המלאה השנייה לראשונה. שתי השנים עדיין לפנינו. רק השנה השנייה מקבלת ציון.')
})[h];
const originYears = h => [...new Set(data.cases.filter(c => c.h === h).map(c => c.year))].sort();
const windowNote = h => {
  const years = originYears(h), start = years[0], end = years.at(-1);
  const first = num('12/12/'+start), last = num('12/12/'+end);
  const firstYear = num(+start+targetYear(h)), lastYear = num(+end+targetYear(h));
  return `<p class="note">${t(
    `Forecasts from ${first} to ${last} · ${h==='q1'?'First quarters':'Target years'} from ${firstYear} to ${lastYear}.`,
    `תחזיות מ־${first} עד ${last} · ${h==='q1'?'הרבעון הראשון בכל שנה':'שנות היעד'} מ־${firstYear} עד ${lastYear}.`
  )} ${periodDetail(h)}</p>`;
};
const grades = () => t(
  'A decline here means trailing the original peer group in both sales growth and net margin. A profitable, growing company can still lag its peers.',
  'ירידה כאן פירושה פיגור אחרי חברות ההשוואה המקוריות גם בצמיחת המכירות וגם בשיעור הרווח הנקי. גם חברה רווחית וצומחת יכולה לפגר אחריהן.'
);
const riskNote = () => t(
  'A missed decline is a negative outcome without a negative call. A false alarm is a negative call on any other outcome. Severe errors reverse positive and negative. The categories overlap.',
  'ירידה שהוחמצה היא תוצאה שלילית ללא תחזית שלילית. התרעת שווא היא תחזית שלילית כשהתוצאה אחרת. בטעות חמורה התחזית חיובית והתוצאה שלילית או להפך. יש חפיפה בין הסוגים.'
);
const group = (id,title,body,open=false) =>
  `<details id="${esc(id)}"${open ? ' open' : ''}><summary>${title}</summary><div class="detail">${body}</div></details>`;
const go = (page,label,h='') => `<a class="go" href="#${page}"${h ? ` data-period="${h}"` : ''}>${label}<span aria-hidden="true">${t('→','←')}</span></a>`;
const table = (title, headings, rows, cls='') =>
  `<div role="region" tabindex="0" aria-label="${esc(title)}" class="scroll ${cls}"><table>
  <caption class="sr">${esc(title)}</caption><thead><tr>${headings.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
  <tbody>${rows.map(([label,...cells])=>`<tr><th scope="row">${label}</th>${cells.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody>
  </table></div><div class="hint">${t('Scroll horizontally to see the full table.','אפשר לגלול לצדדים להמשך הטבלה.')}</div>`;
const metricNames = () => ({
  accuracy: t('Accuracy','דיוק'), misses: t('Missed declines','ירידות שהוחמצו'),
  severe: t('Severe errors','טעויות חמורות'), false: t('False alarms','התרעות שווא')
});
const metricDescription = () => ({
  accuracy:t('Correct directions out of matched outcomes. The dashed line marks the 75% accuracy goal.','תחזיות נכונות מתוך התוצאות שניתנות להשוואה. הקו המקווקו מסמן את יעד הדיוק של 75%.'),
  misses:t('Missed declines out of all negative outcomes. Lower is better.','ירידות שהוחמצו מתוך כל התוצאות השליליות. עדיף שיעור נמוך.'),
  severe:t('Opposite directions out of all matched outcomes. Lower is better.','תחזיות בכיוון הפוך מתוך כל התוצאות שניתנות להשוואה. עדיף שיעור נמוך.'),
  false:t('Negative calls out of all nonnegative outcomes. Lower is better.','תחזיות שליליות מתוך כל התוצאות החיוביות והניטרליות. עדיף שיעור נמוך.')
})[state.metric];
const measure = m => [state.metric === 'accuracy' ? m.hits : m[state.metric],
  state.metric === 'misses' ? m.declines : state.metric === 'false' ? m.n - m.declines : m.n];
const bar = (m,accuracy=false) => {
  const [n,d] = accuracy ? [m.hits,m.n] : measure(m);
  const width = d && valid(n) ? 100*n/d : 0;
  return `<span class="track ${accuracy || state.metric === 'accuracy' ? 'target' : ''}" aria-hidden="true">
    <i class="series-${m.id}" style="width:${width}%"></i></span>`;
};
const uncertainty = () => t(
  'The paired 95% ranges resample connected groups of companies and forecast years together. Repeated companies, few years and missing results can change the ranking. These ranges describe sensitivity to sampling.',
  'הטווחים המזווגים של 95% מבוססים על דגימה חוזרת של קבוצות חברות קשורות ושל שנות תחזית יחד. חברות שחוזרות במדגם, מיעוט שנים ותוצאות חסרות עלולים לשנות את הדירוג. הטווחים ממחישים את הרגישות לבחירת המדגם.'
);
