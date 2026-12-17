const views = {overview,compare,factors,cases,israel,methods};
const currentView = () => Object.hasOwn(views, location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
function sizeTables() {
  for (const area of main.querySelectorAll('.scroll')) {
    area.classList.toggle('wide',area.clientWidth > 0 && area.scrollWidth > area.clientWidth+1);
  }
}
window.addEventListener('resize',sizeTables);
main.addEventListener('toggle',sizeTables,true);
function render(focusSelector='') {
  const view = currentView();
  const open = Array.from(main.querySelectorAll('details[open]'), el => el.id);
  const root = document.documentElement;
  root.lang = t('en','he');
  root.dir = t('ltr','rtl');
  $('#skip').textContent = t('Skip to results','דילוג לתוצאות');
  $('#brand').textContent = t('Company Outlook · Cycle 16','תחזית לחברה · סבב 16');
  document.title = pages()[view] + ' · ' + $('#brand').textContent;
  const lang = $('#language');
  lang.textContent = t('עברית','English');
  lang.lang = t('he','en');
  $('nav').setAttribute('aria-label',t('Report sections','חלקי הדוח'));
  $('nav').innerHTML = Object.entries(pages()).map(([k,label]) =>
    `<a href="#${k}" ${view===k?'aria-current="page"':''}>${label}</a>`).join('');
  main.dataset.view = view;
  main.innerHTML = views[view]();
  open.forEach(id => { const el = document.getElementById(id); if (el) el.open = true; });
  $('footer .wrap').innerHTML = `<span>${t(
    'Offline study · Source links open online in a new tab. No production change.',
    'מחקר מקומי · קישורים למקורות נפתחים ברשת בלשונית חדשה. המודל הפעיל לא השתנה.'
  )}</span><a href="#overview">${t('Results','תוצאות')}</a>`;
  sizeTables();
  if (focusSelector) $(focusSelector)?.focus({preventScroll:true});
}
function clearFilters(clearMethod=true) {
  state.query = '';
  state.page = 0;
  state.result = 'all';
  state.year = 'all';
  if (clearMethod) state.method = 'v7';
}
function updatePeriod(id) {
  state.horizon = id;
  if (!originYears(id).map(String).includes(state.year)) state.year = 'all';
  state.page = 0;
}
function updateList() {
  $('#records').innerHTML = records();
}
$('#language').addEventListener('click', () => {
  state.he = !state.he;
  render('#language');
});
$('#skip').addEventListener('click', ev => {
  ev.preventDefault();
  main.focus();
});
main.addEventListener('click', ev => {
  const button = ev.target.closest('button,a');
  if (!button) return;
  if (button.dataset.period) {
    if (button.hash === '#cases') clearFilters();
    updatePeriod(button.dataset.period);
    if (button.dataset.filter) state.result = button.dataset.filter;
    return;
  }
  if (button.dataset.horizon) {
    updatePeriod(button.dataset.horizon);
    render(`[data-horizon="${state.horizon}"]`);
  } else if (button.id === 'reset') {
    clearFilters();
    render('#query');
  } else if (button.id === 'prev' || button.id === 'next') {
    state.page += button.id === 'next' ? 1 : -1;
    updateList();
    const same = $('#'+button.id);
    (same && !same.disabled ? same : $('#record-head')).focus({preventScroll:true});
  }
});
main.addEventListener('input', ev => {
  if (ev.target.id === 'query') {
    state.query = ev.target.value;
    state.page = 0;
    updateList();
  }
});
main.addEventListener('change', ev => {
  const {id,value} = ev.target;
  if (id === 'metric') {
    state.metric = value;
    render('#metric');
  } else if (['year','method','result'].includes(id)) {
    state[id] = value;
    state.page = 0;
    updateList();
  }
});
window.addEventListener('hashchange', () => {
  render('#main');
  window.scrollTo(0,0);
});
render();
