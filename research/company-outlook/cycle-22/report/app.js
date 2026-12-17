/* Local, read-only reader. Every price, outcome, panel and case comes from data.js. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const main = $('main');
  const study = window.STUDY;
  let he = new URLSearchParams(location.search).get('lang') === 'he';
  const T = (en, hebrew) => he ? hebrew : en;
  const local = text => Array.isArray(text) ? text[he ? 1 : 0] : text;
  const text = val => local(val) ?? '—';
  const E = (tag, cls, ...children) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    for (const child of children) if (child != null) el.append(child);
    return el;
  };
  const num = val => {
    const bdi = E('bdi', '', String(val ?? '—'));
    bdi.dir = 'ltr';
    return bdi;
  };
  // A numeric comparison has its own direction, even inside a Hebrew sentence.
  function prose(value) {
    if (!he || typeof value !== 'string') return value;
    const span=document.createDocumentFragment();
    const units=/(?:[+\-−]?[$₪]?\d+(?:[,.]\d+)*[⅓%]?|—)(?:[ \t]*(?:→|\/|–|×|=)[ \t]*(?:[+\-−]?[$₪]?\d+(?:[,.]\d+)*[⅓%]?|—))*/gu;
    let at=0;
    for(const match of value.matchAll(units)){
      span.append(value.slice(at,match.index),num(match[0]));
      at=match.index+match[0].length;
    }
    span.append(value.slice(at));return span;
  }
  function link(label, url) {
    const a = E('a', '', E('bdi', '', text(label)));
    const target = String(url || '').trim();
    if (!target || /[\u0000-\u001f\\]/.test(target) ||
        (/^(?:[a-z][\w+.\-]*:|\/)/i.test(target) && !/^https?:\/\//i.test(target))) return null;
    a.setAttribute('href', target);
    if (target[0] !== '#') {
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      if (/^https?:/i.test(target)) a.className = 'external';
    }
    return a;
  }
  function btn(label, fn, disabled = false) {
    const b = E('button', '', label);
    b.type = 'button';
    b.onclick = fn;
    b.disabled = disabled;
    return b;
  }
  function select(id, label, opts, active, onChange, cls = '') {
    const sel = E('select');
    sel.id = id;
    for (const [val, name] of opts) {
      const op = E('option', '', text(name));
      op.value = val;
      op.selected = String(val) === String(active);
      sel.append(op);
    }
    sel.onchange = () => onChange(sel.value);
    return E('label', cls, label, sel);
  }
  const modelTitle = ['Early warnings', 'התרעות מוקדמות'];
  const caseTitle = ['Company files', 'תיקי החברות'];
  const unavailable = ['No observations available.', 'אין תצפיות זמינות.'];
  const methodLabel = ['Method', 'שיטה'];
  const refLabel = ['Research reference', 'בסיס למחקר'];
  const byLang = c => c[he ? 'he' : 'en'] || [];
  const safeStudy = study && Array.isArray(study.sections) && study.sections.length;
  const sections = safeStudy ? [
    study.sections[0], {id:'models', title:modelTitle}, {id:'cases', title:caseTitle}, ...study.sections.slice(1)
  ] : [];
  const cases = study?.cases || [];
  const models = study?.models || [];
  let page = 0, query = '', flag = '', industry = '', panel = 0, metric = 'fp', order = 'given';
  let active = 0;
  const expanded = new Set();
  const perPage = 18;
  const iso = x => JSON.stringify(x);
  const distinct = xs => Array.from(new Map(xs.map(x => [iso(x), x])).values());
  const panels = distinct(models.map(m => m.panel || ['Historical comparisons','ההשוואות ההיסטוריות']));
  const pct = (x, digits = 1) => Number.isFinite(x) ? (x * 100).toFixed(digits) + '%' : '—';
  const ratio = (x,d) => Number.isFinite(x) && Number.isFinite(d) && d > 0 ? x/d : null;
  const sum = (...xs) => xs.every(Number.isFinite) ? xs.reduce((a,b) => a+b,0) : null;
  function wilson(x, n) {
    const p = ratio(x,n), z = 1.959963984540054;
    return p === null ? null : Math.max(0,(p + z*z/(2*n) - z*Math.sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n));
  }
  function metrics(m) {
    const {tp,fp,tn,fn,serious,totalSerious} = m;
    const n = sum(tp,fp,tn,fn), hits = sum(tp,tn), work = sum(tp,fp);
    const drops = sum(tp,fn), others = sum(fp,tn);
    const recall = ratio(tp,drops), specificity = ratio(tn,others);
    return {...m, n, hits, work, drops, others,
      acc:ratio(hits,n), lower:wilson(hits,n), severe:ratio(serious,totalSerious),
      precision:ratio(tp,work), recall, specificity, fpr:ratio(fp,others),
      balanced:recall !== null && specificity !== null ? (recall+specificity)/2 : null,
      lost:sum(serious,totalSerious) === null ? null : totalSerious-serious};
  }
  const all = models.map(metrics);
  const known = all.filter(m => !m.new && m.n===665 && m.tp===215 && m.fp===332 && m.totalSerious===53 && m.serious===51);
  const primary = known.find(m=>String(m.name).toLowerCase().includes('pressure')) ?? known[0];
  function track(value, max = 1, cost = false) {
    if (!Number.isFinite(value) || !Number.isFinite(max) || max<=0) return null;
    const fill = E('i');
    fill.style.width = 100 * value/max + '%';
    const box = E('div', 'track' + (cost ? ' cost' : ''), fill);
    box.setAttribute('aria-hidden','true');
    return box;
  }
  function hero(m) {
    const box = E('section','hero',
      E('div','hero-top',
        E('div', '', E('h2','',text(m.name)), E('small','',m.panel ? text(m.panel)+' · ' : '', num(m.n), T(' historical comparisons',' השוואות היסטוריות'))),
        link(T('Compare methods','השוואת השיטות'),'#models')));
    const grid = E('div','hero-grid');
    for (const [label,x,n,context] of [
      [T('Serious declines detected','הרעות חמורות שזוהו'),m.serious,m.totalSerious,T('of serious declines','מכלל ההרעות החמורות')],
      [T('Overall accuracy','דיוק כולל'),m.hits,m.n,T('of all decisions correct','מכלל ההחלטות היו נכונות')],
      [T('False alarms','התרעות שווא'),m.fp,m.work,T('of all warnings','מכלל ההתרעות')]
    ]) {
      grid.append(E('dl','',E('dt','',label), E('dd','',num(x+' / '+n)),
        E('dd','',track(x/n),num(pct(x/n)),' ',context)));
    }
    box.append(grid,E('p','note',T(
      'The 75% accuracy requirement applies to all decisions. The lower limit of the 95% Wilson interval must also reach 75%.',
      'נדרש דיוק של 75% לפחות בכלל ההחלטות. גם הגבול התחתון של רווח הסמך לפי וילסון ברמת סמך של 95% חייב להגיע ל־75% לפחות.')));
    return box;
  }
  function card(c, detailed = false) {
    const [heading, body] = byLang(c);
    const box = E(detailed?'div':'article', detailed?'case-body':'');
    if (heading) box.append(E('h2','',prose(heading)));
    if (body) box.append(E('p','',prose(body)));
    if (c.links?.length) {
      const links = E('div','links');
      for (const [label,url] of c.links) {
        const a = link(label,url);
        if (a) links.append(a);
      }
      if (links.childElementCount) box.append(links);
    }
    return box;
  }
  function table({title,headers=[],rows=[],note,chart}, refs = []) {
    const box = E('section','block');
    const label = title ? text(title) : text(sections[active].title);
    if (title) box.append(E('h2','',label));
    if (note) box.append(E('p','note',prose(text(note))));
    if (!rows.length) {
      box.append(E('p','note',text(unavailable)));
      return box;
    }
    if (chart?.length) box.append(rateChart(headers,rows,chart,label));
    const head = E('tr');
    for (const h of headers) {
      const th = E('th','',text(h));
      th.scope = 'col';
      head.append(th);
    }
    const body = E('tbody');
    rows.forEach((row,i) => {
      const tr = E('tr',refs[i] ? 'reference' : '');
      row.forEach((value,j) => {
        const v = text(value);
        const numeric = typeof v === 'number' || /^[\d%+−/., –—-]+$/.test(v);
        const el = E(j ? 'td' : 'th',j ? (numeric?'numeric':String(v).length>25?'long':'') : '',
          numeric ? num(v) : E('bdi','',v));
        if (!j) {
          el.scope='row';
          if (refs[i]) el.append(E('span','badge ref',text(refLabel)));
        }
        tr.append(el);
      });
      body.append(tr);
    });
    const t = E('table','',E('thead','',head),body);
    t.setAttribute('aria-label',label);
    const scroller = E('div','scroller',t);
    scroller.tabIndex=0;
    scroller.setAttribute('role','region');
    scroller.setAttribute('aria-label',label + T(' · Scroll for all columns',' · אפשר לגלול לכל העמודות'));
    box.append(scroller);
    return box;
  }
  let market='US', reference='pressure', caseMarket='US', match='all';
  function paired() {
    const names=study.names;
    const heading=T('Measured against','השוואה מול');
    const opts=[['US',['United States · diagnosis','ארה״ב · אבחון']],['CN',['Shanghai · historical test','שנגחאי · בדיקה היסטורית']]];
    const box=E('div');box.id='matched';
    const status=E('p','note');status.setAttribute('role','status');
    const lookup=select('reference',heading,study.methods.map(k=>[k,names[k]]),reference,v=>{reference=v;fill();},'panel');
    const tabs=E('div','controls filters',select('market',T('Market','שוק'),opts,market,v=>{market=v;fill();}),lookup,
      select('support',T('Scope','היקף'),[['all',['All methods','כל השיטות']],['new',['Cycle 22 only','מחזור 22 בלבד']],['changed',['Changed decisions','החלטות שהשתנו']]],match,v=>{match=v;fill();}));
    function fill() {
      const set=study.pairs[market][reference];
      const visible=set.filter(r=>(match==='new'?text(names[r[0]]).includes('*'):match==='changed'?r[1]&&r[6]+r[7]+r[8]+r[9]>0:true));
      const rows=visible.map(([k,n,acc,refacc,gap,fp,gain,lost,add,clear,severelost,sev,lo,hi,open,alerts,attempts,lead,first,issued,bal,pr,rec,spec,fpr,miss,sevN,low])=>[names[k],n,acc,refacc,gap,fp,gain,lost,add,clear,severelost,sevN?sev+'/'+sevN:null,lo,hi,open,alerts,attempts,lead,first,issued,bal,pr,rec,spec,fpr,miss,low]);
      status.textContent=T('Reference','שיטת הייחוס')+' · '+text(names[reference])+' · '+rows.length+' '+T('rows','שורות');
      box.replaceChildren(table({title:[ 'Matched differences','הבדלים על מדגם משותף'],
        note:['All rates are percentages. Each row uses only the shared company, cutoff and grade. Gains and losses count actual declines. Added and cleared are false alarms. Intervals cover the accuracy change in percentage points. Reviews include unknown outcomes. Intervals are shown for planned comparisons where measurable. Lead is median days to annual publication, then to the first observed interim decline. Follow-up rows use later evidence. A dash means unavailable.',
        'כל השיעורים באחוזים. כל שורה משווה אותן חברות באותו מועד ועל אותה תוצאה. תוספות ואובדן זיהוי מתייחסים להרעות בפועל. התרעות שנוספו והוסרו הן התרעות שווא. הטווח מתאר את שינוי הדיוק בנקודות אחוז בהשוואות שתוכננו וניתנות למדידה. מספר הבדיקות כולל תוצאות חסרות. זמן ההקדמה הוא חציון הימים עד לדוח השנתי ועד לדוח הביניים הראשון שבו נצפתה הרעה. בדיקה חוזרת מבוססת על מידע מאוחר יותר. מקף מציין נתון חסר.'],
        headers:[methodLabel,['Pairs','זוגות'],['Accuracy','דיוק'],['Reference','ייחוס'],['Δ pp','שינוי בנק׳ אחוז'],['False','שווא'],['Gained','זיהוי נוסף'],['Lost','אובדן זיהוי'],['Added','נוספו'],['Cleared','הוסרו'],['Serious lost','חמורות שאבדו'],['Serious caught','חמורות שזוהו'],['95% low','95% תחתון'],['95% high','95% עליון'],['Unresolved pairs','זוגות ללא תוצאה'],['All reviews','כל הבדיקות'],['Attempts','ניסיונות'],['Days to FY','ימים לשנתי'],['Days to interim','ימים לביניים'],['Issued','סווגו'],['Balanced','דיוק מאוזן'],['Precision','דיוק ההתרעות'],['Recall','רגישות'],['Specificity','סגוליות'],['False positive rate','שיעור התרעות שווא'],['Missed','החמצות'],['Wilson low','וילסון תחתון']],rows}));
    }
    main.append(tabs,status,box);fill();
  }
  function shocks() {
    const labels=[['Exposed sales','מכירות חשופות'],['Contribution %','שיעור תרומה באחוזים'],['Input spend','עלות תשומות'],['Price decline %','ירידת מחיר באחוזים'],['Volume decline %','ירידת כמות באחוזים'],['Input inflation %','התייקרות תשומות באחוזים']];
    const form=E('div','controls shocks');
    const result=E('div','pane');
    result.setAttribute('role','status');
    const initial=[80,25,20,2,5,10];
    const fields=initial.map((v,i)=>{
      const el=E('input');el.type='number';el.min='0';el.step='any';el.dir='ltr';el.value=v;
      if(i!==5) el.max='100';
      form.append(E('label','',text(labels[i]),el));
      el.oninput=calc;
      return el;
    });
    function calc(){
      const [e,c,i,p,q,u]=fields.map((f,n)=>f.valueAsNumber/([1,3,4,5].includes(n)?100:1));
      if(fields.some(f=>!f.validity.valid||!Number.isFinite(f.valueAsNumber))||e<=0||i>e*(1-c)+1e-10){
        result.replaceChildren(T('Use valid percentages, positive exposure and input spend within the exposed variable costs.','יש להזין אחוזים תקינים, חשיפה חיובית ותשומות בגבולות העלות המשתנה החשופה.'));return;
      }
      const s=100-e*(p+q-p*q), op=4-e*(p*(1-q)+c*q)-i*(1-q)*u;
      const items=[[T('Sales','מכירות'),s],[T('Operating result','תוצאה תפעולית'),op],[T('Margin %','שיעור רווח תפעולי באחוזים'),s>0?op*100/s:null],[T('Profit needed to regain 4% margin','תוספת רווח לחזרה לשיעור של 4%'),s>0?Math.max(0,s*.04-op):null]];
      result.replaceChildren(E('div','hero-grid',...items.map(([title,x])=>E('dl','',E('dt','',title),E('dd','',num(x===null?'—':x.toFixed(2)))))));
    }
    const reset=btn(T('Reset illustration','איפוס ההמחשה'),()=>{fields.forEach((f,i)=>f.value=initial[i]);calc();});
    form.append(reset);main.append(form,result);calc();
  }

  function section(s) {
    if (s.intro) main.append(E('p','lede',prose(text(s.intro))));
    if (s.id==='pairs') paired();
    if (s.id==='risk') shocks();
    if (active === 0 && primary) main.append(hero(primary));
    if (s.cards?.length) main.append(E('div','cards',...s.cards.map(c=>card(c))));
    for (const spec of s.tables || []) main.append(table(spec));
  }
  // Additional rate comparisons are opt-in. Never infer a denominator or convert a fraction.
  const selectedColumns = new Map();
  function rateChart(headers,rows,columns,label) {
    const fig = E('figure','pane supplementary');
    const plot = E('div','plot');
    const desc = E('p','note');
    desc.setAttribute('role','status');
    const id = 'chart-'+main.querySelectorAll('.supplementary').length;
    const draw = k => {
      selectedColumns.set(columns,k);
      const key = text(headers[k]);
      desc.replaceChildren(key,' · ',num('0 – 100%'),T(' · See the table for counts and units.',' · המספרים והיחידות מופיעים בטבלה.'));
      plot.replaceChildren();
      for (const row of rows) {
        const value = text(row[k]);
        const clean = String(value).trim().replace(/\s*%$/, '');
        const f = /^\d+(?:\.\d+)?$/.test(clean) && Number(clean)<=100 ? Number(clean)/100 : null;
        plot.append(E('div','item extra',E('strong','',E('bdi','',text(row[0]))),
          E('div','',E('div','value',num(f===null?'—':clean+'%')),track(f))));
      }
    };
    const initial = selectedColumns.get(columns) ?? columns[0];
    fig.append(E('figcaption','',select(id,T('Chart measure','מדד בתרשים'),columns.map(k=>[k,headers[k]]),initial,k=>draw(Number(k))),desc),plot);
    fig.setAttribute('aria-label',label);
    draw(initial);
    return fig;
  }
  const measures = {
    fp:['False alarms','התרעות שווא'], severe:['Serious declines detected','שיעור הזיהוי של הרעות חמורות'],
    acc:['Overall accuracy','דיוק כולל'], lower:['95% Wilson lower bound','גבול וילסון תחתון 95%'],
    balanced:['Balanced accuracy','דיוק מאוזן'], precision:['Warning precision','שיעור ההתרעות הנכונות'],
    recall:['Recall','שיעור זיהוי ההרעות'], specificity:['Specificity','סגוליות'],
    fpr:['False positive rate','שיעור חיוביים שגויים'],
    tp:['Declines detected','הרעות שזוהו'], fn:['Missed declines','הרעות שלא זוהו'],
    lost:['Missed serious declines','הרעות חמורות שלא זוהו'], work:['Warnings','התרעות'],
    tn:['Correct no-warning calls','החלטות נכונות שלא להתריע']
  };
  const rateKeys = ['severe','acc','lower','balanced','precision','recall','specificity','fpr'];
  const counts = {acc:['hits','n'],precision:['tp','work'],recall:['tp','drops'],specificity:['tn','others'],fpr:['fp','others'],severe:['serious','totalSerious']};
  const modelName = m => text(m.name) + (m.new && !String(text(m.name)).includes('*') ? ' *' : '');
  function scale(rows,key) {
    if (rateKeys.includes(key)) return 1;
    const base = ({fp:'others',tp:'drops',tn:'others',fn:'drops',lost:'totalSerious',work:'n'})[key];
    return Math.max(0,...rows.map(m => m[base] ?? 0));
  }
  function plotValue(m,key,limit) {
    const field = m[key];
    const label = rateKeys.includes(key) ? pct(field,key==='lower'?2:1) : field;
    const basis = counts[key];
    const detail = basis && Number.isFinite(field) ? m[basis[0]]+' / '+m[basis[1]] : null;
    return E('div','', E('div','value',num(label),detail ? E('small','',num(detail)) : null),
      track(field,limit,['fp','fpr','fn','lost'].includes(key)));
  }
  function comparePanel() {
    const rows = all.filter(m => iso(m.panel || panels[0]) === iso(panels[panel]));
    if (order!=='given') rows.sort((a,b) => {
      const x = a[metric],y = b[metric];
      if (!Number.isFinite(x)) return Number.isFinite(y) ? 1 : 0;
      if (!Number.isFinite(y)) return -1;
      return order==='asc' ? x-y : y-x;
    });
    const extra = metric==='severe' ? 'fp' : 'severe';
    const limits = [metric,extra].map(k=>scale(rows,k));
    const title = text(panels[panel]);
    const figure = E('figure','pane',E('figcaption','',E('h2','',title),
      E('p','note',T('Each row shows the number of eligible comparisons. Bars start at zero. Exact counts and rates follow below.',
                     'בכל שורה מוצג מספר ההשוואות המתאימות. הסרגלים מתחילים באפס. המספרים והשיעורים המלאים מופיעים בטבלה שבהמשך.'))));
    if (distinct(rows.map(m => [m.n,m.drops,m.totalSerious])).length>1) {
      figure.append(E('p','caution',T('Eligibility varies across rows. Use the paired comparisons for decisions. Raw counts from different populations can mislead.',
            'מספר התצפיות המתאימות משתנה בין השורות. יש להסתמך על השוואות מזווגות. השוואה ישירה של ספירות ממדגמים שונים עלולה להטעות.')));
    }
    const plot = E('div','plot');
    const axis = E('div','item axis',E('strong','',text(methodLabel)));
    [metric,extra].forEach((k,i)=>{
      const high = rateKeys.includes(k) ? '100%' : limits[i];
      axis.append(E('strong','',text(measures[k]),E('small','',num('0 – '+high))));
    });
    plot.append(axis);
    for (const m of rows) {
      const name = E('strong','',E('bdi','',modelName(m)),' ',E('small','',num('('+ (m.n ?? '—') +')')));
      if (m.recommended) name.append(E('span','badge ref',text(refLabel)));
      plot.append(E('div','item',name,plotValue(m,metric,limits[0]),plotValue(m,extra,limits[1])));
    }
    figure.append(plot);
    const td = [
      ['Comparisons','השוואות'],measures.acc,measures.lower,measures.severe,measures.fp,measures.tp,measures.fn,
      measures.tn,measures.lost,measures.work,measures.precision,measures.recall,measures.specificity,measures.fpr,
      measures.balanced,['Serious declines','הרעות חמורות']
    ];
    const withNotes = rows.some(m=>m.note);
    const matrix = table({
      title:['Counts and rates','מספרים ושיעורים'],
      note:['The Wilson interval describes observed accuracy. Repeated firms and shared shocks can make it too narrow. The false positive rate divides false alarms by all cases without deterioration. Scroll across for more columns. A dash means no estimate.',
            'רווח הסמך לפי וילסון מתאר את הדיוק שנמדד. חברות חוזרות וזעזועים משותפים עלולים לגרום לרווח סמך צר מדי. שיעור החיוביים השגויים הוא מספר התרעות השווא חלקי מספר המקרים ללא הרעה. אפשר לגלול לצדדים לשאר העמודות. מקף מציין שאין אומדן.'],
      headers:[methodLabel,...td,...(withNotes?[['Timing and scope','עיתוי והיקף']]:[])],
      rows:rows.map(m=>[modelName(m),m.n,pct(m.acc,2),pct(m.lower,2),pct(m.severe,2),m.fp,m.tp,m.fn,m.tn,
        m.lost,m.work,pct(m.precision,2),pct(m.recall,2),pct(m.specificity,2),pct(m.fpr,2),pct(m.balanced,2),
        Number.isFinite(m.serious) && Number.isFinite(m.totalSerious) ? m.serious+' / '+m.totalSerious : null,...(withNotes?[m.note]:[])])
    },rows.map(m=>m.recommended));
    $('plots').replaceChildren(figure,matrix);
    $('plot-status').textContent = title+' · '+rows.length+' '+T('methods','שיטות')+' · '+text(measures[metric]);
  }
  function compare() {
    main.append(E('p','lede',T(
      'Compare false alarms with serious declines caught. A follow-up decision uses later evidence and gives less time to act.',
      'אפשר להשוות את מספר התרעות השווא לשיעור הזיהוי של הרעות חמורות. החלטה בבדיקה חוזרת נעזרת במידע מאוחר יותר ומשאירה פחות זמן לפעולה.')));
    if (!all.length) {main.append(E('p','note',text(unavailable)));return;}
    const controls = E('div','controls filters',
      select('panel',T('Evidence','מדגם'),panels.map((p,i)=>[i,p]),panel,v=>{panel=Number(v);comparePanel();},'panel'),
      select('measure',T('Compare by','מדד להשוואה'),Object.entries(measures),metric,v=>{metric=v;comparePanel();}),
      select('order',T('Order','סדר הצגה'),[['given',['Study order','לפי המחקר']],['asc',['Low to high','מהנמוך לגבוה']],['desc',['High to low','מהגבוה לנמוך']]],order,v=>{order=v;comparePanel();}));
    const status = E('p','note');
    status.id='plot-status';
    status.setAttribute('role','status');
    const plots = E('div'); plots.id='plots';
    main.append(controls,E('p','note',T('* marks a new Cycle 22 method. The research reference is for comparison only.','כוכבית (*) מציינת שיטה חדשה ממחזור 22. בסיס המחקר משמש להשוואה בלבד.')),status,plots);
    comparePanel();
  }
  const flags = {
    false:['False alarm','התרעת שווא'],miss:['Serious decline missed','הרעה חמורה שלא זוהתה'],
    switch:['New method changed a call','שינוי בהחלטה בשיטה חדשה'],apparent:['Apparent recovery','התאוששות לכאורה'],repeated:['Repeated warning','התרעה חוזרת'],disagree:['Disagreement','מחלוקת בין השיטות']
  };
  const index = cases.map((c,i) => ({c,i,words:[c.name,c.date,c.industry,c.en,c.he].flat().join(' ').toLowerCase()}));
  const industries = distinct(cases.map(c=>c.industry).filter(Boolean));
  const caseTags = item => (item.flags || []).filter(k=>Object.hasOwn(flags,k));
  function file({c,i}) {
    const detail = E('details','case');
    const head = E('div','',E('strong','',E('bdi','',text(c.name))),E('small','',
      c.date?num(c.date):null,c.industry && c.date?' · ':'',c.industry?text(c.industry):null));
    const tags = E('div','case-head',...caseTags(c).map(k=>E('span','badge '+k,text(flags[k]))));
    detail.append(E('summary','',head,tags),card(c,true));
    detail.open=expanded.has(i);
    detail.ontoggle = () => {
      if (!detail.isConnected) return;
      if (detail.open) expanded.add(i);
      else expanded.delete(i);
    };
    return detail;
  }
  function showCases() {
    const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const hits = index.filter(({c,words:body})=>
      (!caseMarket || c.market===caseMarket) &&
      (!flag || caseTags(c).includes(flag)) &&
      (!industry || iso(c.industry)===industry) &&
      words.every(word=>body.includes(word)));
    const n = hits.length;
    const last = Math.max(0,Math.ceil(n/perPage)-1);
    page = Math.min(last,page);
    const start = page*perPage;
    const end = Math.min(start+perPage,n);
    const status = $('case-status');
    const result = $('results');
    const change = step => {
      page+=step;
      showCases();
      status.focus({preventScroll:true});
      status.scrollIntoView({block:'start'});
    };
    const pager = () => E('div','',
      btn(T('Previous','הקודם'),()=>change(-1),page===0),
      btn(T('Next','הבא'),()=>change(1),page===last));
    $('pager').replaceChildren(...(last?[pager()]:[]));
    if (n) {
      if (n===1) status.textContent=T('1 matching file','תיק מתאים אחד');
      else status.replaceChildren(num((start+1)+'–'+end),T(' of ',' מתוך '),num(n),T(' files',' תיקים'));
      const selected = [caseMarket==='US'?T('United States','ארה״ב'):caseMarket==='CN'?T('Shanghai','שנגחאי'):'',flag ? text(flags[flag]) : '', industry ? text(JSON.parse(industry)) : ''].filter(Boolean);
      if (selected.length) status.append(' · '+selected.join(' · '));
      result.replaceChildren(...hits.slice(start,end).map(file));
      if (last) result.append(E('div','pagers',E('small','',T('Page ','עמוד '),num((page+1)+' / '+(last+1))),pager()));
    } else {
      status.textContent = T('No matching files. Clear the filters to start again.','לא נמצאו תיקים מתאימים. אפשר לאפס את המסננים ולנסות שוב.');
      result.replaceChildren();
    }
  }
  function files() {
    if (!cases.length) {main.append(E('p','note',text(unavailable)));return;}
    main.append(E('p','lede',T(
      'Open a dated record to inspect the evidence. A company can appear more than once, and one record can carry several labels.',
      'אפשר לפתוח כל תיק כדי לבחון את הראיות במועד ההחלטה. חברה עשויה להופיע יותר מפעם אחת, ולאותו תיק יכולות להיות כמה תוויות.')));
    const search = E('input');
    search.id='search';search.type='search';search.dir='auto';
    search.autocomplete='off';search.value=query;
    search.placeholder=T('Name, date or evidence','שם, תאריך או ממצא');
    search.oninput=()=>{query=search.value;page=0;showCases();};
    const any = ['All','הכול'];
    const marketPicker = select('case-market',T('Market','שוק'),[['US',['United States','ארה״ב']],['CN',['Shanghai','שנגחאי']],['',any]],caseMarket,v=>{caseMarket=v;page=0;for(const op of $('filter').options)if(op.value)op.textContent=text(flags[op.value])+' ('+cases.filter(c=>(!caseMarket||c.market===caseMarket)&&caseTags(c).includes(op.value)).length+')';showCases();});
    const filter = select('filter' ,T('Reason for review','סיבת הבדיקה'),
      [['',any],...Object.entries(flags).map(([key,l])=>[key,text(l)+' ('+cases.filter(c=>(!caseMarket||c.market===caseMarket)&&caseTags(c).includes(key)).length+')'])],
      flag,v=>{flag=v;page=0;showCases();});
    const industrySelect = select('industry',T('Industry','ענף'),
      [['',any],...industries.map(v=>[iso(v),text(v)]).sort((a,b)=>a[1].localeCompare(b[1],he?'he':'en'))],
      industry,v=>{industry=v;page=0;showCases();});
    const reset = btn(T('Reset','איפוס'),()=>{
      query=flag=industry='';page=0;
      $('filter').value=$('industry').value=search.value='';
      $('case-market').value=caseMarket='US';$('case-market').dispatchEvent(new Event('change'));
      expanded.clear();
      showCases();
      search.focus();
    });
    reset.id='reset';
    const form = E('div','controls filters', E('label','search',T('Search in both languages','חיפוש בשתי השפות'),search),marketPicker,filter,industrySelect,reset);
    const status = E('small');
    status.setAttribute('role','status');
    status.id='case-status'; status.tabIndex=-1;
    const pager = E('div');pager.id='pager';
    const result = E('div');result.id='results';
    main.append(form,E('div','pagers',status,pager),result);
    showCases();
  }
  const narrow = matchMedia('(max-width:950px)');
  function nav() {
    const rail = E('div','rail');
    const label = T('Contents','תוכן העניינים');
    const menu = E('details','',E('summary','',label),rail);
    const root = $('contents');
    root.setAttribute('aria-label',label);
    for (const [i,s] of sections.entries()) {
      const a = link(s.title,'#'+s.id);
      a.prepend(E('span','',String(i+1).padStart(2,'0')));
      if (active===i) a.setAttribute('aria-current','page');
      a.onclick = () => {
        menu.open=false;
        if (active===i) {main.focus(); window.scrollTo(0,0);}
      };
      rail.append(a);
    }
    root.replaceChildren(narrow.matches ? menu : rail);
    if (!narrow.matches) {
      const a = rail.children[active];
      root.scrollTop=Math.max(0,a.offsetTop+a.offsetHeight-root.clientHeight+30);
    }
  }
  function render(focus) {
    document.documentElement.lang=he?'he':'en';
    document.documentElement.dir=he?'rtl':'ltr';
    $('brand').textContent=T('Company Outlook','תחזית לחברה');
    $('cycle').textContent=T('Cycle 22','מחזור 22');
    $('language').textContent=T('עברית','English');
    $('language').lang=he?'en':'he';$('language').dir=he?'ltr':'rtl';
    $('skip').textContent=T('Skip to findings','דילוג לממצאים');
    if (!safeStudy) {
      main.replaceChildren(E('h1','',T('Research data missing','נתוני המחקר חסרים')),
        E('p','',T('Keep data.js beside index.html and reload, or open standalone.html.','יש לשמור את הקובץ data.js לצד index.html ולטעון מחדש, או לפתוח את standalone.html.')),
        btn(T('Reload','טעינה מחדש'),()=>location.reload()));
      return;
    }
    const s = sections[active];
    document.title=text(s.title)+' · '+$('brand').textContent+' · 22';
    nav();
    main.replaceChildren(E('h1','',text(s.title)));
    if (s.id==='models') compare();
    else if (s.id==='cases') files();
    else section(s);
    const previous = sections[active-1],next=sections[active+1];
    const foot = E('div','footnav',
      previous ? link(T('Previous · ','הקודם · ')+text(previous.title),'#'+previous.id) : E('span'),
      next ? link(T('Next · ','הבא · ')+text(next.title),'#'+next.id) :
        link(T('Back to findings','חזרה לממצאים'),'#'+sections[0].id));
    main.append(foot);
    $('foot').textContent=T(
      'Local research · Historical evidence cannot establish prospective accuracy. External sources require a connection.',
      'מחקר מקומי · ראיות היסטוריות אינן מוכיחות את הדיוק בתחזיות עתידיות. פתיחת מקורות חיצוניים דורשת חיבור לרשת.');
    if (focus) {main.focus({preventScroll:true});window.scrollTo(0,0);}
  }
  function pageAtHash() {
    const id=location.hash.slice(1);
    active=Math.max(0,sections.findIndex(s=>s.id===id));
  }
  $('skip').onclick=e=>{e.preventDefault();main.focus();main.scrollIntoView();};
  $('language').onclick=()=>{
    he=!he;
    try {
      const url = new URL(location.href);
      url.searchParams.set('lang',he?'he':'en');
      history.replaceState(null,'',url);
    } catch (_) { /* Some browsers restrict file URLs. The in-memory selection still works. */ }
    render(false);
  };
  window.addEventListener('hashchange',()=>{pageAtHash();render(true);});
  narrow.addEventListener('change',()=>{if (safeStudy) nav();});
  pageAtHash();
  render(false);
})();
