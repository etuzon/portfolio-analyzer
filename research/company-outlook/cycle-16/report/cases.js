const results = () => ({
  all:t('All attempts','כל הניסיונות'), right:t('Correct','תחזית נכונה'), wrong:t('Incorrect','תחזית שגויה'),
  misses:t('Missed decline','ירידה שהוחמצה'), false:t('False alarm','התרעת שווא'), severe:t('Severe error','טעות חמורה'),
  fixed:t('Corrected v6','תיקון טעות של v6'), lost:t('Lost a v6 hit','החמצה אחרי הצלחה של v6'),
  unavailable:t('Ungraded','ללא ציון')
});
const direction = key => ({up:t('Positive','חיובי'),flat:t('Neutral','ניטרלי'),down:t('Negative','שלילי')})[key] || t('Unknown','לא ידוע');
const callFor = c => state.method === 'neutral' ? 'flat' : c[state.method];
const statusOf = c => {
  const a = c.actual, m = callFor(c);
  const severity = a && m && a !== 'flat' && m !== 'flat' && m !== a;
  return {
    all:true, right:!!a && a===m, wrong:!!a && a!==m,
    misses:a==='down' && m!=='down', false:!!a && a!=='down' && m==='down',
    severe:!!severity, unavailable:!a,
    fixed:!!a && a!==c.v6 && a===m, lost:!!a && a===c.v6 && a!==m
  };
};
function caseEvidence(c) {
  const labels = factorText();
  const join = list => list.length ? list.map(id=>labels[id][0]).join(' · ') : t('None','אין');
  const band = {
    'growth':t('Sales growth','צמיחת המכירות'),
    'margin':t('Net margin','שיעור הרווח הנקי'),
    'growth margin':t('Both sales growth and net margin','צמיחת המכירות ושיעור הרווח הנקי')
  };
  return `<div class="evidence">
    <h2>${t('Evidence by','מידע עד')} ${num('12/12/'+c.year)}</h2>
    <p><strong>${t('Adverse indicators','סימני אזהרה')} (${c.warnings.length})</strong> · ${join(c.warnings)}</p>
    <p><strong>${t('Insufficient evidence','נתונים חסרים או סותרים')} (${c.unknown.length})</strong> · ${join(c.unknown)}</p>
    ${c.axis ? `<p><strong>${t('v7 errors by measure','מדדים שגויים בגרסה v7')}</strong> · ${band[c.axis]}</p>
      <p class="note">${c.v7===c.actual ? t(
        'The overall neutral call matched. The individual bands could still differ because many combinations produce the same neutral classification.',
        'התחזית הניטרלית הכללית הייתה נכונה. עדיין ייתכן פער בסיווג המדדים הבודדים, משום שצירופים רבים מובילים לאותה תוצאה ניטרלית.'
      ) : t(
        'The projected gap and the actual gap were in different bands. The warnings above were available at the cutoff. They do not establish that this error was preventable.',
        'הפער החזוי והפער שנמדד בפועל השתייכו לתחומים שונים. סימני האזהרה לעיל היו זמינים במועד התחזית. אין בכך הוכחה שהיה אפשר למנוע את הטעות.'
      )}</p>` : ''}
  </div>`;
}
function caseRecord(c) {
  const st = statusOf(c);
  const badge = ['right','unavailable','severe','misses','false','wrong'].find(id=>st[id]);
  const label = results()[badge];
  const name = `<bdi class="issuer" dir="ltr">${esc(c.name)}</bdi>`;
  const text = `<span class="company">${name}<small>${num(`12/12/${c.year}`)} · ${period(c.h,c.year)}</small></span>
    <span class="labelled">${t('Predicted','תחזית')}<strong>${direction(callFor(c))}</strong></span>
    <span class="labelled">${t('Actual','תוצאה')}<strong>${direction(c.actual)}</strong></span>
    <span class="badge ${st.right?'pass':st.unavailable?'unk':'fail'}">${label}</span>`;
  const why = {
    target:t('Target company','חברת היעד'), peer:t('At least one peer','לפחות חברה אחת בקבוצת ההשוואה'), both:t('Target company and peers','חברת היעד וחברות ההשוואה')
  };
  const names = methodNames();
  const missing = c.reason ? `<p class="callout">${why[c.reason]} · ${t(
    'Missing or inconsistent evidence prevents grading. The original peer group is unchanged.',
    'אין די נתונים עקביים למתן ציון. קבוצת ההשוואה המקורית נשמרה.'
  )}</p>` : '';
  const fallback = c.fallback ? `<p class="note">${t(
    'The full group used the backup method because some v7 inputs could not be reconciled.',
    'הקבוצה כולה עברה לשיטת הגיבוי מפני שלא ניתן ליישב חלק מהנתונים שנדרשים לגרסה v7.'
  )} ${names[c.h==='current'?'nine':'q3']}.</p>` : '';
  const evidence = table(c.name + ' · ' + c.year + ' · ' + t('Target less peer median, in percentage points','חברת היעד פחות החציון בקבוצה, בנקודות אחוז'),
    [t('Gaps (points)','פערים (נקודות אחוז)'),t('Sales growth','צמיחה במכירות'),t('Net margin','שיעור רווח נקי'),t('Direction','כיוון')],
    [[names.q3,pp(c.q3G),pp(c.q3M),direction(c.q3)],
     [names.v7,pp(c.predG),pp(c.predM),direction(c.v7)],
     [t('Outcome','תוצאה'),pp(c.g),pp(c.m),direction(c.actual)]]);
  return group(`case-${c.h}-${c.year}-${c.cik}`, text,
    `${missing}${fallback}${evidence}
    <p class="note">${t('Target minus peer median. The direction uses unrounded figures. A dash means a value is unavailable.','חברת היעד פחות החציון בקבוצת ההשוואה. הכיוון נקבע לפני עיגול. קו מציין נתון חסר.')}</p>
    ${caseEvidence(c)}
    <dl class="alternatives">${Object.entries(names).map(([k,l])=>`<div><dt>${l}</dt><dd>${direction(k==='neutral'?'flat':c[k])}</dd></div>`).join('')}</dl>
    <p class="note">${t('Issuer ID','מזהה החברה')} ${num(esc(c.cik))} · ${t('Peer IDs','מזהי החברות בקבוצה')} ${esc(c.peers).split(' ').map(num).join(' ')}</p>
    ${refs(link(c.source,t('Q3 filing','דוח הרבעון השלישי')),link(c.outcome,t('Target period filing','דוח לתקופת היעד')))}`);
}
const perPage = 8;
function matchedCases() {
  const query = state.query.toLowerCase().trim();
  return data.cases.filter(c => c.h === state.horizon &&
    (state.year === 'all' || String(c.year) === state.year) &&
    statusOf(c)[state.result] &&
    (!query || (c.name + ' ' + c.cik).toLowerCase().includes(query)));
}
function records() {
  const list = matchedCases();
  const first = state.page * perPage, last = Math.min(first + perPage, list.length);
  const text = list.length ? t(
    `Showing ${num(`${first+1}–${last}`)} of ${count(list.length)} attempts`,
    `מוצגות רשומות ${num(`${first+1}–${last}`)} מתוך ${count(list.length)} ניסיונות`
  ) : t('No matching cases. Clear the filters or try a different period.','אין מקרים מתאימים. אפשר לנקות סינון או לבחור תקופה אחרת.');
  const pager = list.length > perPage ?
    `<div class="pager"><button id="prev" ${first === 0?'disabled':''}>${t('Previous','הקודם')}</button>
        <button id="next" ${last === list.length?'disabled':''}>${t('Next','הבא')}</button></div>` : '';
  return `<div class="record-head" tabindex="-1" id="record-head"><span role="status" aria-live="polite">${text}</span>${pager}</div>
    ${list.slice(first,last).map(caseRecord).join('')}`;
}
function cases() {
  const options = Object.fromEntries(originYears(state.horizon).map(y=>[`y${y}`,y]));
  const years = `<label>${t('Forecast year','שנת התחזית')}<select id="year">
    <option value="all">${t('All years','כל השנים')}</option>
    ${Object.values(options).map(y=>`<option value="${y}" ${String(y)===state.year?'selected':''}>${y}</option>`).join('')}</select></label>`;
  return `<h1>${t('Company predictions','תחזיות לפי חברה')}</h1>
    ${periods()}${windowNote(state.horizon)}
    <div class="filters box">
      <label>${t('Company or SEC identifier','חברה או מספר מזהה ברשות האמריקאית')}<input type="search" id="query" dir="auto" autocomplete="off" value="${esc(state.query)}"></label>
      ${select('method',t('Method','שיטה'),methodNames())}${years}
      ${select('result',t('Result','תוצאה'),results())}
      <button id="reset">${t('Clear filters','ניקוי סינון')}</button>
    </div>
    <p class="note">${t('Open any row for the sales and margin gaps, earlier warnings, alternatives and filing links. A severe reversal can also be a missed decline or a false alarm.','פתיחת שורה מציגה את פערי הצמיחה והרווחיות, סימני האזהרה המוקדמים, התחזיות החלופיות וקישורים לדוחות. טעות חמורה יכולה להיחשב גם לירידה שהוחמצה או להתרעת שווא.')}</p>
    <div id="records">${records()}</div>
    ${examples()}`;
}
