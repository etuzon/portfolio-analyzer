(() => {
  'use strict';
  const D = window.STUDY;
  const $ = (selector, parent=document) => parent.querySelector(selector);
  const $$ = (selector, parent=document) => Array.from(parent.querySelectorAll(selector));
  const main = $('#main');
  let lang = new URLSearchParams(location.search).get('lang') === 'he' ? 'he' : 'en';
  const t = (en, he) => lang === 'he' ? he : en;
  const raw = x => x && typeof x === 'object' ? x[lang] : x;
  const escape = x => String(x ?? '').replace(/[<>"'&]/g, c =>
    ({'<':'&lt;','>':'&gt;', '"':'&quot;',"'":'&#39;','&':'&amp;'}[c]));
  const s = x => escape(raw(x));
  const narrative = x => {
    const content = s(x);
    if (lang === 'en') return content;
    // Keep complete negative numbers, dates and intervals together inside RTL prose.
    return content.replace(/(?<![&\w#])[+−-]?\d+(?:,\d{3})*(?:\.\d+)?%?(?:\s*[\/–−→]\s*[+−-]?\d+(?:,\d{3})*(?:\.\d+)?%?)*/g,
      token => '<bdi dir="ltr">' + token + '</bdi>');
  };
  const paragraphs = content => (Array.isArray(content) ? content : [content]).filter(Boolean)
    .map(x => '<p class="copy">' + narrative(x) + '</p>').join('');
  const valid = Number.isFinite;
  const num = x => '<bdi dir="ltr">' + escape(x) + '</bdi>';
  const n = x => valid(x) ? x.toLocaleString('en-US') : '—';
  const count = x => num(n(x));
  const signedCount = x => valid(x)?num((x>0?'+':x<0?'−':'')+n(Math.abs(x))):'—';
  const pct = x => valid(x) ? num(x < 75 && x.toFixed(2) === '75.00' ? '<75%' : x.toFixed(2) + '%') : '—';
  const ratio = (a,b) => num(n(a) + ' / ' + n(b));
  const rate = (a,b) => valid(a) && b > 0 ? 100 * a / b : null;
  const change = x => {
    if (!valid(x)) return '—';
    let places = 2;
    while (places < 8 && ((x < -.5 && Number(x.toFixed(places)) === -.5) || (x && !Number(x.toFixed(places))))) places++;
    return num((x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(places));
  };
  const date = x => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x) ?
    '<time dir="ltr" datetime="' + x + '">' + x.split('-').reverse().join('/') + '</time>' : s(x) || '—';
  const link = ([label, url], file=false, context='') => {
    if (typeof url !== 'string' || !/^(https:\/\/|(?:\.\.?\/)*[.a-z\d_-]+[./])/i.test(url) || /[\x00-\x1f\\]/.test(url)) return s(label);
    const ext = url.split(/[?#]/)[0].split('.').pop();
    const icon = file && !url.startsWith('https:') && /^[a-z\d]{1,8}$/i.test(ext) ? escape(ext.toUpperCase()) : '↗';
    const name=context?' aria-label="'+s(label)+' · '+escape(context)+'"':'';
    return '<a target="_blank" rel="noopener noreferrer"'+name+' href="' + escape(url) + '"><span>' + s(label) + '</span><span aria-hidden="true">' + icon + '</span></a>';
  };
  const links = list => list?.length ? '<div class="links">' + list.map(l => link(l)).join('') + '</div>' : '';
  const empty = () => '<p class="empty">' + t('No matching records. Clear the filters to start again.','לא נמצאו תוצאות. אפשר לאפס את המסננים ולנסות שוב.') + '</p>';
  const status = id => '<div id="' + id + '" class="tally" role="status" aria-atomic="true"></div>';
  const fold = (id,title,body) => '<details id="' + id + '" class="fold"><summary>' + title + '</summary><div class="seq">' + body + '</div></details>';
  const item = (id, title, body, open=false) => '<details class="item" id="' + id + '"' + (open?' open':'') + '><summary>' + title + '</summary><div class="inside flow">' + body + '</div></details>';
  const tag = (label, cls='') => '<span class="tag ' + cls + '">' + label + '</span>';
  const table = (label, heads, rows, current=-1, cls='') => {
    if (!rows.length) return '';
    const cells = rows.map(([first,...rest],i) => '<tr' + (current===i?' class="current"':'') + '><th scope="row">' + first + '</th>' +
      rest.map(x => '<td>' + x + '</td>').join('') + '</tr>').join('');
    return '<div class="scroll ' + cls + '" role="group" aria-label="' + label + '"><table><caption class="sr">' + label + '</caption><thead><tr>' +
      heads.map(x => '<th scope="col">' + x + '</th>').join('') + '</tr></thead><tbody>' + cells +
      '</tbody></table></div><p class="hint">' + t('Scroll sideways to see all columns.','אפשר לגלול לצדדים כדי לראות את כל העמודות.') + '</p>';
  };
  const triptych = items => '<dl class="triptych">' + items.map(([k,v]) =>
    '<div><dt>' + k + '</dt><dd>' + narrative(v) + '</dd></div>').join('') + '</dl>';
  const grid = items => '<dl class="numbers-grid">' + items.map(([k,v]) => '<div><dt>' + k + '</dt><dd>' + v + '</dd></div>').join('') + '</dl>';
  const choose = (id,label,options,value) => '<label>' + label + '<span class="select-wrap"><select id="' + id + '">' +
    options.map(([k,v]) => '<option value="' + escape(k) + '"' + (String(k) === String(value) ? ' selected' : '') + '>' +
      s(v) + '</option>').join('') + '</select><span class="selected" aria-hidden="true"></span></span></label>';
  function mirrorChoices() {
    for (const node of $$('select',main)) {
      const text=node.selectedOptions[0]?.textContent||'—';
      if (node.nextElementSibling.textContent!==text) node.nextElementSibling.textContent=text;
    }
  }
  const search = (id,label,value) => '<label>' + label + '<input id="' + id + '" dir="auto" type="search" autocomplete="off" value="' + escape(value) + '"></label>';
  const reset = '<button type="button" id="reset"></button>';
  const all = () => ['',t('All','הכול')];
  const normalized = x => String(x ?? '').normalize('NFKD').replace(/[\u0300-\u036f\u0591-\u05c7]/g,'').toLowerCase().trim();
  const key = x => x && typeof x==='object' ? x.en : x;
  const searchText = (...values) => normalized(values.map(v => v && typeof v==='object' ? [v.en,v.he].join(' ') : v).join(' '));
  const byName = (a,b) => String(raw(a)).localeCompare(String(raw(b)),lang,{numeric:true,sensitivity:'base'});
  const uniqueOptions = list => [...new Map(list.filter(Boolean).map(x => [key(x),x])).entries()].sort((a,b)=>byName(a[1],b[1]));
  const target = () => t('A decline means the operating margin fell by more than 0.5 percentage points. A fall of exactly 0.5 does not qualify.',
    'ירידה נרשמת כששיעור הרווח התפעולי פוחת ביותר מחצי נקודת אחוז. ירידה של חצי נקודת אחוז בדיוק אינה נכללת.');
  const labels = () => ({
    accuracy:t('Accuracy','דיוק'), balanced:t('Balanced accuracy','דיוק מאוזן'),
    precision:t('Precision','שיעור התרעות מוצדקות'), recall:t('Recall','שיעור זיהוי'),
    fpRate:t('False alarm rate','שיעור התרעות שווא'), missRate:t('Miss rate','שיעור החמצות'),
    coverage:t('Graded share','שיעור המקרים שנבדקו'), issued:t('Forecast coverage in sample','כיסוי התחזיות במדגם'),
    graded:t('Graded','נבדקו'), severe:t('Severe misses','החמצות חמורות'), method:t('Method','שיטה'),
    netTP:t('Net detections vs Q3','שינוי נטו בזיהויים מול רבעון 3'), netFP:t('Net false alarms vs Q3','שינוי נטו בהתרעות שווא מול רבעון 3'),
    tp:t('Detected','זוהו'), fn:t('Missed','הוחמצו'), fp:t('False alarms','התרעות שווא'), tn:t('Correct non-warnings','ללא צורך בהתרעה')
  });
  function metrics(row, total) {
    const {tp,fp,fn,tn,issued} = row;
    if (![tp,fp,fn,tn].every(x=>Number.isInteger(x) && x>=0)) throw Error('Invalid counts');
    const graded = tp+fp+fn+tn;
    const a = rate(tp,tp+fn), b = rate(tn,tn+fp);
    const fractions = {accuracy:[tp+tn,graded], precision:[tp,tp+fp], recall:[tp,tp+fn], fpRate:[fp,fp+tn],
      missRate:[fn,tp+fn], coverage:[graded,total], issued:[issued,total]};
    const m = Object.fromEntries(Object.entries(fractions).map(([k,v])=>[k,rate(...v)]));
    return {...row,...m,fractions,graded,forecastCount:issued,balanced:valid(a)&&valid(b)?(a+b)/2:null};
  }
  const state = {
    group:0, measure:'accuracy',
    cases:{group:0, method:'', compare:'', query:'', year:'', result:'', industry:'', page:0},
    factors:{query:'', category:'', sort:'research', tested:''},
    stories:{query:'', category:'', sort:'research'}
  };
  const indexed = new Map();
  // Cross-link only an exact company name in one article and one comparison group.
  const articleFor=new Map(), panelFor=new Map();
  function connectStories() {
    const names=new Map();
    for (const c of D.cases) {
      if (typeof c.name!=='string'||!c.name) continue;
      if (!names.has(c.name)) names.set(c.name,new Set());
      names.get(c.name).add(c.group??0);
    }
    for (const x of D.stories) {
      if (names.get(x.name)?.size!==1||D.stories.filter(s=>s.name===x.name).length!==1) continue;
      const group=names.get(x.name).values().next().value;
      articleFor.set(x.name,x._index);
      panelFor.set(x._index,group);
    }
  }
  const records = g => indexed.get(g) || [];
  const actual = c => Object.hasOwn(c,'actual') ? c.actual : valid(c.delta) ? c.delta < -.5 : null;
  const bool = x => typeof x === 'boolean';
  const prediction = (c,id) => c.calls && Object.hasOwn(c.calls,id) ? c.calls[id] : null;
  const result = (c,id) => {
    const warning=prediction(c,id), event=actual(c);
    return !bool(warning) ? 'missing' : !bool(event) ? 'unknown' : warning ? (event?'tp':'fp') : event?'fn':'tn';
  };
  const resultNames = () => ({
    tp:t('Detected decline','ירידה שזוהתה'), fn:t('Missed decline','ירידה שהוחמצה'),
    fp:t('False alarm','התרעת שווא'), tn:t('Correct non-warning','לא נדרשה התרעה'),
    missing:t('No forecast','אין תחזית'), unknown:t('Outcome unavailable','התוצאה אינה זמינה')
  });
  const pairNames = () => ({
    gained:t('New detections','ירידות שנוספו לזיהוי'), lost:t('New misses','החמצות חדשות'),
    extra:t('New false alarms','התרעות שווא חדשות'), avoided:t('Avoided false alarms','התרעות שווא שנחסכו')
  });
  const warningLabel = (c,id) => prediction(c,id) === true ? t('Warning','התרעה') :
    prediction(c,id) === false ? t('No warning','ללא התרעה') : t('No forecast','אין תחזית');
  const resultTag = x => tag(resultNames()[x],({tp:'good',tn:'good',fn:'miss',fp:'bad'})[x] || '');
  function tally(rows,method) {
    const counts={tp:0,fn:0,fp:0,tn:0,missing:0,unknown:0};
    for (const c of rows) counts[result(c,method)]++;
    return counts;
  }
  const checked = new Map();
  function reconciles(g,m) {
    const id=g+'|'+m.id;
    if (!checked.has(id)) {
      const values=tally(records(g),m.id);
      checked.set(id,records(g).length>0 && ['tp','fn','fp','tn'].every(k=>values[k]===m[k]));
    }
    return checked.get(id);
  }
  const toRecords = (g,m,r='') => '#companies?g='+g+'&m='+encodeURIComponent(m)+'&r='+encodeURIComponent(r);
  const methods = g => D.groups[g].rows;
  const scope = (id,value,available=false) => choose(id,t('Study group and horizon','קבוצת הבדיקה ואופק התחזית'),
    D.groups.map((g,i)=>[i,g.title]).filter(([i])=>!available || records(i).length),value);

  function overview() {
    const g=D.groups[0], row=g.rows[0], m=row && metrics(row,g.total);
    const entry = (code,label) => {
      const text=count(m[code])+' '+label;
      return reconciles(0,m) && m[code] ? '<a href="'+toRecords(0,m.id,code)+'">'+text+'</a>' : '<span>'+text+'</span>';
    };
    const split = (title,yes,no,a,b) => {
      const total=m[yes]+m[no];
      return '<div class="pair"><p class="kind">'+title+' · '+count(total)+'</p><div class="split" aria-hidden="true">'+
        (total ? '<i style="width:'+rate(m[yes],total)+'%"></i><b style="width:'+rate(m[no],total)+'%"></b>' : '')+
        '</div><div class="numbers">'+entry(yes,a)+entry(no,b)+'</div></div>';
    };
    const box = m ? '<aside class="outcome"><h2>'+s(m.name)+'</h2><p class="meta">'+s(g.title)+'</p>'+
      '<div class="readout"><span class="total">'+pct(m.accuracy)+'</span><small>'+t('Accuracy','דיוק')+' · '+
      ratio(...m.fractions.accuracy)+' '+t('correct','תחזיות נכונות')+
      '<br>'+t('Graded','נבדקו')+' · '+ratio(m.graded,g.total)+'</small></div>'+
      split(t('Margin declines','ירידות בשיעור הרווח'), 'tp','fn', t('detected','זוהו'),t('missed','הוחמצו'))+
      split(t('Other outcomes','יתר המקרים'), 'tn','fp', t('correct non-warnings','ללא צורך בהתרעה'),t('false alarms','התרעות שווא'))+'</aside>' : '';
    return '<section class="feature"><div class="intro flow"><h1>'+t('Can contracts warn of a margin decline?','האם חוזים יכולים להתריע על ירידה ברווחיות?')+'</h1>'+
      '<p class="lead">'+narrative(D.summary[0])+'</p><p class="meta">'+
      t('The test compares the next full financial year with the year still underway.','הבדיקה משווה את שנת הכספים המלאה הבאה לשנה שטרם הסתיימה.')+
      ' '+target()+'</p><div class="quick">'+
      (records(0).length ? '<a href="'+toRecords(0,m?.id||'')+'">'+t('Inspect predictions','עיון בתחזיות')+'</a>' : '')+
      '<a href="#studies">'+t('Read company cases','ניתוח חברות')+'</a></div></div>'+box+'</section>';
  }
  function explanations() {
    return {
      accuracy:t('Correct forecasts among graded decisions. The dashed line marks the 75% objective.','תחזיות נכונות מתוך המקרים שנבדקו. הקו המקווקו מסמן את היעד של 75%.'),
      balanced:t('Average of the detection rate and the share of other outcomes correctly identified. Both outcomes must be present.','ממוצע שיעור הזיהוי של הירידות ושיעור הזיהוי של שאר התוצאות. נדרשים מקרים משני הסוגים.'),
      precision:t('Actual declines among warnings. Undefined if the method never warned.','ירידות בפועל מתוך ההתרעות. ללא התרעות המדד אינו מוגדר.'),
      recall:t('Declines detected among all declines.','ירידות שזוהו מתוך כל הירידות.'),
      fpRate:t('False alarms among cases without a qualifying decline. A smaller share is better.','התרעות שווא מתוך המקרים שבהם לא נרשמה ירידה לפי ההגדרה. שיעור נמוך עדיף.'),
      missRate:t('Undetected declines among all declines. A smaller share is better.','ירידות שהוחמצו מתוך כל הירידות. שיעור נמוך עדיף.'),
      coverage:t('Graded decisions among all initial attempts in this group.','מקרים שנבדקו מתוך כל הניסיונות בקבוצה זו.'),
      issued:t('Forecasts retained for this comparison among all initial attempts, including forecasts without an outcome. Individual methods may reach more companies outside the comparison.','תחזיות שנכללו בהשוואה זו מתוך כלל הניסיונות, כולל תחזיות ללא תוצאה. מחוץ להשוואה ייתכן כיסוי רחב יותר לכל שיטה.')
    };
  }
  function plot(g,index,measure) {
    const label=labels(), rows=g.rows.map(r=>metrics(r,g.total));
    const bars=rows.map((m,i)=>{
      const val=m[measure], frac=m.fractions[measure];
      const interval=measure==='accuracy'&&valid(m.lo)&&valid(m.hi);
      const whisker=interval?'<span class="whisker" style="left:'+m.lo+'%;width:'+(m.hi-m.lo)+'%"></span>':'';
      return '<div class="plot-row'+(!i?' first':'')+'"><span class="name">'+s(m.name)+'</span>'+
        '<span class="track'+(measure==='accuracy'?' goal':'')+(interval?' ranged':'')+(valid(val)?'':' missing')+'" dir="ltr" aria-hidden="true">'+
        (valid(val)?'<i style="width:'+val+'%"></i>':'')+whisker+'</span><strong>'+pct(val)+'</strong><span class="ratio">'+
        (frac ? ratio(...frac) : '<span class="sr">'+label.graded+' </span>'+count(m.graded))+'</span></div>';
    }).join('');
    const ranges=measure==='accuracy'&&rows.some(m=>valid(m.lo)&&valid(m.hi))?
      t('Thin lines show the reported accuracy ranges where available. Open the table for endpoints.',
        'הקווים הדקים מציגים את טווחי הדיוק שדווחו כשיש אומדן. אפשר לפתוח את הטבלה כדי לראות את הגבולות.')+' ':'';
    const chart = '<figure aria-label="'+label[measure]+'"><figcaption class="meta">'+explanations()[measure]+' '+ranges+
      t('A dash means unavailable.','מקף מציין נתון חסר.')+'</figcaption><div class="plot">'+
      '<span class="axis" aria-hidden="true">'+label.method+'</span><span class="ticks axis" dir="ltr" aria-hidden="true"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></span>'+
      '<span class="axis num" aria-hidden="true">'+t('Rate','שיעור')+'</span><span class="axis num" aria-hidden="true">'+(measure==='balanced'?label.graded:t('Count','מספר'))+'</span>'+bars+'</div></figure>';
    const heads=[label.method,label.graded,label.tp,label.fn,label.fp,label.tn,label.severe,label.accuracy,t('Accuracy range','טווח הדיוק'),label.balanced,label.precision,label.recall,label.coverage];
    const ledger=rows.map(m=>[
      reconciles(index,m) ? '<a href="'+toRecords(index,m.id)+'">'+s(m.name)+'</a>' : s(m.name),
      ...[m.graded,m.tp,m.fn,m.fp,m.tn,m.severe].map(count),pct(m.accuracy),
      valid(m.lo)&&valid(m.hi)?num(m.lo.toFixed(2)+'% – '+m.hi.toFixed(2)+'%'):'—',
      ...[m.balanced,m.precision,m.recall,m.coverage].map(pct)
    ]);
    const title=t('All counts, rates and accuracy ranges','כל הספירות, השיעורים וטווחי הדיוק');
    const notes=rows.filter(m=>m.note).map(m=>'<p class="meta"><b>'+s(m.name)+'</b> · '+narrative(m.note)+'</p>').join('');
    const navigate=records(index).length ?
      '<div class="quick"><a href="'+toRecords(index,rows[0]?.id||'')+'">'+t('Explore this group','בדיקת התחזיות בקבוצה')+'</a></div>' : '';
    return '<h3>'+s(g.title)+' · '+t('Attempts','ניסיונות')+' '+count(g.total)+'</h3><p class="copy">'+narrative(g.note)+'</p>'+
      (rows.some(m=>m.graded)?'':'<p class="notice">'+t('No graded decisions in this comparison.','אין מקרים שניתנים לבדיקה בהשוואה זו.')+'</p>')+
      (rows.length?chart+fold('ledger',title,table(title,heads,ledger,0,'metrics')+notes):'')+navigate;
  }
  function results() {
    const g=D.groups[state.group], label=labels();
    const options=Object.keys(explanations()).filter(k=>k!=='issued'||g.rows.some(r=>valid(r.issued))).map(k=>[k,label[k]]);
    if (!options.some(([k])=>k===state.measure)) state.measure='accuracy';
    return overview()+'<section class="panel flow" id="comparison" tabindex="-1"><h2>'+t('Compare early warnings','השוואת התרעות מוקדמות')+'</h2>'+
      '<div class="controls">'+scope('group',state.group)+choose('measure',t('Measure','מדד'),options,state.measure)+'</div>'+
      '<div class="flow" id="chart" aria-live="polite">'+plot(g,state.group,state.measure)+'</div><div id="shifts" class="footnote seq">'+pairPanel(state.group)+'</div></section>'+
      (D.summary.length>1?'<section class="seq"><h2>'+t('What matters for an investor','מה חשוב למשקיע')+'</h2><div class="storyline">'+paragraphs(D.summary.slice(1))+'</div></section>':'')+
      '<div class="quick"><a href="#factors">'+t('Review each indicator','בדיקת כל סימן בנפרד')+'</a><a href="#validation">'+t('Check methods and sources','עיון בשיטות ובמקורות')+'</a></div>';
  }

  // Pair only decisions with two actual calls and one observed outcome.
  const transition = (c,a,b) => {
    if (![actual(c),prediction(c,a),prediction(c,b)].every(bool)) return null;
    if (prediction(c,a)===prediction(c,b)) return 'same';
    return actual(c) ? (prediction(c,a)?'gained':'lost') : prediction(c,a)?'extra':'avoided';
  };
  function shifts(list,a,b) {
    const counts={gained:0,lost:0,extra:0,avoided:0,same:0};
    for (const c of list) {
      const change=transition(c,a,b);
      if (change) counts[change]++;
    }
    return counts;
  }
  function pairPanel(g) {
    const candidates=methods(g).filter(m=>reconciles(g,m));
    if (candidates.length<2) return '';
    const pane=state.pair ||= {};
    if (!candidates.some(m=>m.id===pane.a)) pane.a=candidates[0].id;
    const others=candidates.filter(m=>m.id!==pane.a);
    if (!others.some(m=>m.id===pane.b)) pane.b=(others.find(m=>m.id==='q3own')||others[0]).id;
    if (!records(g).some(c=>bool(actual(c)))) return '';
    const options=arr=>arr.map(r=>[r.id,r.name]);
    const values=shifts(records(g),pane.a,pane.b);
    const total=Object.values(values).reduce((u,v)=>u+v,0);
    const links=Object.entries(pairNames()).map(([k,label])=> {
      const text=label+' '+count(values[k]);
      return values[k]?'<a href="'+toRecords(g,pane.a,k)+'&b='+encodeURIComponent(pane.b)+'">'+text+'</a>':'<span>'+text+'</span>';
    }).join('');
    return '<h3>'+t('Where did the two methods disagree?','באילו מקרים השיטות חלקו זו על זו?')+'</h3><div class="pair-options">'+
      choose('candidate',t('Method to examine','השיטה הנבדקת'),options(candidates),pane.a)+
      choose('reference',t('Compared with','בהשוואה אל'),options(others),pane.b)+'</div>'+
      '<p class="meta">'+t('Only graded decisions shared by both methods count. The changes below are from the comparison method to the one being examined.',
      'רק מקרים שנבדקו בשתי השיטות נכללים. השינויים מוצגים במעבר משיטת ההשוואה לשיטה הנבדקת.')+'</p>'+
      '<div class="transitions">'+links+'</div><p class="meta">'+
      t('Same decision','החלטה זהה')+' · '+ratio(values.same,total)+'</p>';
  }
  function timeline(c) {
    const events=(c.events||[]).map(e=>({...e,kind:e.date>c.date?'later':'before'}));
    events.push({date:c.date,kind:'today',text:t('Forecast cutoff','המועד האחרון לחיזוי')});
    events.sort((a,b)=>String(a.date).localeCompare(String(b.date)));
    const wait=valid(c.lead)?'<p class="meta">'+t('Days from the decision to the outcome filing','ימים ממועד החיזוי עד לפרסום התוצאה')+' · '+count(c.lead)+
      '. '+t('Market prices may have reacted earlier.','מחירי השוק עשויים היו להגיב קודם לכן.')+'</p>':'';
    const article=articleFor.has(c.name)?'<div class="quick"><a href="#studies?entry='+articleFor.get(c.name)+'">'+
      t('Read the company case','עיון בניתוח החברה')+'</a></div>':'';
    return '<h3>'+t('Disclosure timeline','ציר הזמן של הדיווחים')+'</h3>'+wait+'<ol class="chronology">'+events.map(e=>
      '<li class="'+e.kind+'">'+date(e.date)+(e.kind==='later'?' · <span class="small">'+t('After the cutoff','לאחר מועד החיזוי')+'</span>':'')+
      '<p>'+narrative(e.text)+'</p>'+(e.url?link([t('Original disclosure','הדיווח המקורי'),e.url],false,String(e.date).split('-').reverse().join('/')):'')+'</li>'
    ).join('')+'</ol>'+links(c.links)+article;
  }
  const size=10;
  const severeName=()=>t('Profit to loss','מעבר מרווח להפסד');
  const points=()=>t('pp','נק׳ אחוז');
  function targetPeriod(c) {
    const h=D.groups[c.group??0].horizon;
    if (!['q1','current','future','long'].includes(h)) return '';
    const y=Number(c.date.slice(0,4))+({q1:1,current:0,future:1,long:2})[h];
    const interval=x=>h==='q1'?t('Q1 '+x,'רבעון ראשון '+num(x)):t('FY '+x,'שנת '+num(x));
    return '<p class="period">'+interval(y)+t(' vs ',' לעומת ')+interval(y-1)+'</p>';
  }
  function decision(c) {
    const p=state.cases, r=result(c,p.method);
    const rows=methods(p.group), selected=rows.findIndex(m=>m.id===p.method);
    const delta=valid(c.delta)?change(c.delta)+' '+points():'—';
    const title='<span class="listing case"><span><bdi class="subject" dir="auto">'+s(c.name)+'</bdi>'+
      (c.industry?'<span class="small">'+s(c.industry)+'</span>':'')+'</span>'+
      '<span><span class="sr">'+t('Decision date','מועד החיזוי')+' </span>'+date(c.date)+'</span>'+
      '<span>'+resultTag(r)+'<span class="small">'+warningLabel(c,p.method)+'</span></span>'+
      '<span><span class="sr">'+t('Actual change in operating margin','שינוי בפועל בשיעור הרווח התפעולי')+' </span><b>'+delta+'</b>'+
      (c.severe?'<span class="small">'+severeName()+'</span>':'')+'</span></span>';
    const heads=[labels().method,t('Forecast','תחזית'),t('Result','תוצאה')];
    const comparison=table(t('Decisions for','תחזיות עבור')+' '+s(c.name)+' · '+s(c.date.split('-').reverse().join('/')),heads,rows.map(m=>[
      s(m.name),warningLabel(c,m.id),resultTag(result(c,m.id))
    ]),selected,'decision');
    return item('record-'+c._index,title,'<div class="access"><section class="seq">'+timeline(c)+'</section>'+
      '<section class="seq"><h3>'+t('What each method predicted','מה חזתה כל שיטה')+'</h3>'+targetPeriod(c)+'<p class="meta">'+
      t('Operating margin change','השינוי בשיעור הרווח התפעולי')+' · '+delta+'</p>'+comparison+'</section></div>');
  }
  const newCases = (g,method='',outcome='',compare='') => {
    const p=state.cases;
    Object.assign(p,{group:g,method,compare,result:outcome,page:0,year:'',industry:'',query:''});
  };
  function normalizeCases() {
    const p=state.cases;
    if (!records(p.group).length) p.group=indexed.keys().next().value;
    const rows=methods(p.group);
    if (!rows.some(m=>m.id===p.method)) p.method=rows[0].id;
    if (p.compare===p.method||!rows.some(m=>m.id===p.compare)) p.compare='';
    const outcomes={...resultNames(), severe:t('Missed profit-to-loss decline','החמצת ירידה שהפכה רווח להפסד')};
    if (p.compare) {
      delete outcomes.missing;
      delete outcomes.unknown;
      Object.assign(outcomes,pairNames());
    }
    if (!Object.hasOwn(outcomes,p.result)) p.result='';
    return outcomes;
  }
  function companies() {
    const p=state.cases;
    const title='<h1>'+t('Inspect a prediction','בדיקת תחזית לחברה')+'</h1>';
    if (!indexed.size) return title+empty();
    const outcomes=normalizeCases();
    const g=D.groups[p.group], list=records(p.group);
    const opts=g.rows.map(r=>[r.id,r.name]);
    const industries=uniqueOptions(list.map(c=>c.industry));
    const years=uniqueOptions(list.map(c=>c.date.slice(0,4)));
    const controls='<div class="filter-panel seq"><div class="fields">'+scope('caseGroup',p.group,true)+
      choose('method',labels().method,opts,p.method)+
      choose('compare',t('Compare with','השוואה אל'),[['',t('No comparison','ללא השוואה')],...opts.filter(([id])=>id!==p.method)],p.compare)+'</div>'+
      '<div class="fields extra"><div class="field-search">'+search('query',t('Company','חברה'),p.query)+'</div>'+
      choose('result',t('Result','תוצאה'),[all(),...Object.entries(outcomes)],p.result)+
      choose('industry',t('Industry','ענף'),[all(),...industries],p.industry)+
      choose('year',t('Decision year','שנת החיזוי'),[all(),...years],p.year)+reset+'</div></div>';
    return '<div class="seq">'+title+'<p class="copy">'+t('Open a record for dated disclosures and all methods. Changes in operating margin are in percentage points.',
      'פתחו רשומה כדי לעיין בדיווחים לפי תאריך ובתחזית של כל שיטה. השינוי בשיעור הרווח התפעולי נמדד בנקודות אחוז.')+' '+target()+'</p></div>'+controls+
      '<div class="seq"><h2>'+s(g.title)+'</h2><p class="copy meta">'+narrative(g.note)+'</p>'+
      (p.compare?'<p class="callout">'+t('Only cases with a known outcome and forecasts from both methods are shown. New errors and detections describe the switch to the first method.',
      'מוצגים רק מקרים עם תוצאה ידועה ותחזית משתי השיטות. השגיאות והזיהויים החדשים מתייחסים למעבר לשיטה הראשונה.')+'</p>':'')+
      status('count')+'<div id="records" class="seq"></div></div>';
  }
  function casesList() {
    const p=state.cases, query=normalized(p.query);
    const list=records(p.group).filter(c=>
      (!query||searchText(c.name,c.cik).includes(query))&&(!p.year||c.date.startsWith(p.year))&&(!p.industry||key(c.industry)===p.industry)&&
      (!p.compare||transition(c,p.method,p.compare)) );
    const selected=list.filter(c=>{
      if (!p.result) return true;
      if (p.result==='severe') return result(c,p.method)==='fn' && c.severe;
      if (Object.hasOwn(pairNames(),p.result)) return transition(c,p.method,p.compare)===p.result;
      return result(c,p.method)===p.result;
    });
    const start=p.page*size, end=Math.min(start+size,selected.length);
    $('#count').innerHTML=t('Matching decisions','תחזיות מתאימות')+' · '+ratio(selected.length,list.length)+
      (selected.length?' · '+t('Showing','מוצגות')+' '+num((start+1)+'–'+end):'');
    const pageCount=Math.ceil(selected.length/size);
    const pages=pageCount>1?'<div class="pager"><button type="button" id="prev" '+(p.page?'':'disabled')+'>'+t('Previous','הקודם')+
      '</button><span class="tally">'+t('Page','עמוד')+' '+ratio(p.page+1,pageCount)+'</span><button type="button" id="next" '+
      (p.page+1>=pageCount?'disabled':'')+'>'+t('Next','הבא')+'</button></div>':'';
    const totals=tally(list,p.method);
    const tags=(p.compare?{...shifts(list,p.method,p.compare)}:totals);
    const options=p.compare?pairNames():Object.fromEntries(Object.entries(resultNames()).filter(([k])=>totals[k]||k===p.result));
    const chips=list.length?'<div class="chips" role="group" aria-label="'+t('Filter by result','סינון לפי תוצאה')+'">'+
      Object.entries(options).map(([k,v])=>'<button type="button" data-result="'+k+'" aria-pressed="'+(p.result===k)+'">'+v+' · '+n(tags[k])+'</button>').join('')+'</div>':'';
    $('#records').innerHTML=chips+(selected.length?'<div class="list">'+selected.slice(start,end).map(decision).join('')+'</div>'+pages:empty());
  }

  function factorNumbers(f) {
    if (!f.method) return null;
    const group=D.groups[f.group??0], row=group.rows.find(m=>m.id===f.method);
    if (!row) return null;
    const m=metrics(row,group.total), q=group.rows.find(r=>r.id==='q3own');
    if (q && m.graded>0 && m.tp+m.fn===q.tp+q.fn && m.tn+m.fp===q.tn+q.fp) {
      m.netTP=m.tp-q.tp;
      m.netFP=m.fp-q.fp;
    }
    return m;
  }
  function factor(f) {
    const m=factorNumbers(f), l=labels(), g=f.group??0;
    const order=state.factors.sort;
    const metric=['precision','recall','accuracy','balanced','netTP','netFP'].includes(order)?order:'accuracy';
    const shown=metric==='netTP'||metric==='netFP'?signedCount(m?.[metric]):pct(m?.[metric]);
    const comparison=m?'<b>'+l[metric]+' · '+shown+'</b><span class="small">'+l.graded+' · '+count(m.graded)+'</span>':
      tag(f.test?t('Evidence note','הערה על הראיות'):t('No separate estimate','אין אומדן נפרד'));
    const title='<span class="listing factor"><span class="subject">'+s(f.name)+'</span><span>'+s(f.category)+'</span><span>'+comparison+'</span></span>';
    const why=triptych([[t('Why it might matter','מדוע זה חשוב'),f.why],[t('When it becomes visible','מתי ניתן לזהות'),f.when],[t('What could mislead','מה עלול להטעות'),f.false]]);
    const note=f.test?'<p class="callout">'+narrative(f.test)+'</p>':'';
    let extra='';
    if (m) {
      const stats=grid([[l.graded,ratio(m.graded,D.groups[g].total)],[l.accuracy,pct(m.accuracy)],[l.balanced,pct(m.balanced)],
        [l.precision,pct(m.precision)],[l.recall,pct(m.recall)],[l.tp,count(m.tp)],[l.fn,count(m.fn)],[l.fp,count(m.fp)],
        [l.tn,count(m.tn)],[l.severe,count(m.severe)],
        ...(valid(m.netTP)?[[l.netTP,signedCount(m.netTP)],[l.netFP,signedCount(m.netFP)]]:[])]);
      const qualifier=s(f.name)===s(m.name)||s(D.groups[g].title).includes(s(m.name))?'':s(m.name)+' · ';
      extra='<section class="seq footnote"><h2>'+qualifier+s(D.groups[g].title)+'</h2>'+stats+
        (valid(m.lo)&&valid(m.hi)?'<p class="meta">'+t('Accuracy range','טווח הדיוק')+' · '+num(m.lo.toFixed(2)+'% – '+m.hi.toFixed(2)+'%')+'</p>':'')+
        '<p class="copy meta">'+narrative(D.groups[g].note)+'</p><div class="quick"><a href="#results?g='+g+'">'+t('Compare methods','השוואת שיטות')+'</a>'+
        (reconciles(g,m)?'<a href="'+toRecords(g,m.id)+'">'+t('Inspect predictions','עיון בתחזיות')+'</a>':'')+'</div></section>';
    }
    return item('factor-'+f._index,title,why+note+extra+links(f.links));
  }
  function filterPage(id,list,title,lead,order) {
    const p=state[id], categories=uniqueOptions(list.map(x=>x.category));
    const tested=id==='factors'?choose('tested',t('Evidence','ראיות'),[all(),['yes',t('With a comparison table','עם טבלת השוואה')],['no',t('Notes only','הערות בלבד')]],p.tested):'';
    return '<div class="seq"><h1>'+title+'</h1><p class="lead">'+lead+'</p></div><div class="filter-panel"><div class="filters'+(tested?' with-test':'')+'">'+
      search('query',id==='factors'?t('Find an indicator','חיפוש סימן אזהרה'):t('Find a company or topic','חיפוש חברה או נושא'),p.query)+
      choose('category',t('Category','קטגוריה'),[all(),...categories],p.category)+tested+choose('sort',t('Order by','מיון לפי'),order,p.sort)+reset+
      '</div></div><div class="seq"><div class="utility">'+status('count')+'<button type="button" id="expand"></button></div><div class="list" id="records"></div></div>';
  }
  function factors() {
    const l=labels();
    return filterPage('factors',D.factors,t('What could give an early warning?','מה עשוי להתריע על הידרדרות?'),
      t('Each indicator stands alone. Sorting ranks the observed results on each indicator’s own sample. A higher rank can reflect different companies or fewer warnings. A dash means the measure is unavailable.',
      'כל סימן נבחן בנפרד. המיון מדרג את התוצאות שנמדדו במדגם של כל סימן. מקום גבוה יותר עשוי לנבוע מהרכב שונה של חברות או ממיעוט התרעות. מקף מציין מדד חסר.'),
      [['research',t('Research order','סדר המחקר')],['name',t('Name','שם')],...['accuracy','balanced','precision','recall','netTP','netFP','graded'].map(k=>[k,l[k]])]);
  }
  function story(x,open) {
    const title='<span class="listing story"><bdi class="subject" dir="auto">'+s(x.name)+'</bdi><span>'+s(x.category)+'</span>'+date(x.date)+'</span>';
    const body=triptych([[t('Known at the time','מה היה ידוע'),x[lang].signal],
      [t('What followed','מה קרה בהמשך'),x[lang].then],[t('Investment implications','משמעות למשקיע'),x[lang].action]]);
    const group=panelFor.get(x._index);
    const related=valid(group)?'<div class="quick"><a href="'+toRecords(group,methods(group)[0].id)+'&amp;entry='+x._index+'">'+
      t('Explore this company’s predictions','בדיקת התחזיות לחברה')+'</a></div>':'';
    return item('story-'+x._index,title,body+links(x.links)+related,open);
  }
  function studies() {
    return filterPage('stories',D.stories,t('What could an investor have known?','מה יכול היה המשקיע לדעת?'),
      t('Read the original signal before the outcome. These selected histories illustrate decisions and counterexamples. Their frequency cannot establish a success rate.',
      'תחילה בחנו את הסימן המקורי, ואז את התוצאה. הדוגמאות נבחרו כדי להמחיש החלטות ומקרים סותרים. אין להסיק מתדירותן על שיעור ההצלחה.'),
      [['research',t('Research order','סדר המחקר')],['name',t('Company','חברה')],['date',t('Earliest first','מהמוקדם למאוחר')]]);
  }
  function updateExpand() {
    const button=$('#expand');
    if (!button) return;
    const records=$$('#records details');
    button.hidden=!records.length;
    button.textContent=records.every(d=>d.open)?t('Collapse all','סגירת הכול'):t('Expand all','פתיחת הכול');
  }
  function catalogue(id) {
    const p=state[id], q=normalized(p.query), isStudy=id==='stories';
    const filtered=D[id].filter(x=>{
      if (p.category && key(x.category)!==p.category) return false;
      if (p.tested && (p.tested==='yes')!==Boolean(factorNumbers(x))) return false;
      if (!q) return true;
      return (isStudy?searchText(x.name,x.category,...Object.values(x.en),...Object.values(x.he)):
        searchText(x.name,x.category,x.why,x.when,x.false,x.test)).includes(q);
    });
    if (p.sort==='name') filtered.sort((a,b)=>byName(a.name,b.name));
    else if (p.sort==='date') filtered.sort((a,b)=>String(a.date).localeCompare(String(b.date)));
    else if (p.sort!=='research') filtered.sort((a,b)=>{
      const x=factorNumbers(a)?.[p.sort], y=factorNumbers(b)?.[p.sort];
      if (!valid(x)||!valid(y)) return Number(valid(y))-Number(valid(x));
      return p.sort==='netFP'?x-y:y-x;
    });
    $('#count').innerHTML=(isStudy?t('Cases','מקרים'):t('Indicators','סימנים'))+' · '+ratio(filtered.length,D[id].length);
    const tip=p.sort==='netTP'||p.sort==='netFP'?'<p class="callout">'+
      t('Each change compares counts on the same graded decisions with the third quarter. More detections rank first. Fewer false alarms rank first. Larger samples can produce larger changes in both directions.',
        'כל שינוי משווה ספירות באותם מקרים מול הרבעון השלישי. זיהויים רבים יותר והתרעות שווא מעטות יותר מדורגים ראשונים, כל מדד בנפרד. במדגמים גדולים אפשר לקבל שינויים גדולים יותר בשני הכיוונים.')+'</p>':'';
    $('#records').innerHTML=filtered.length?tip+filtered.map((x,i)=>isStudy?story(x,i===0):factor(x)).join(''):empty();
    updateExpand();
  }

  function block(section,i,id) {
    const title=s(section.title);
    const ledger=section.columns?.length&&section.rows?.length?table(title,section.columns.map(s),
      section.rows.map(row=>row.map(cell=>cell===null?'—':narrative(cell)))):'';
    return '<section class="panel seq" id="'+id+'-'+i+'" tabindex="-1"><h2>'+title+'</h2>'+paragraphs(section.body)+ledger+links(section.links)+'</section>';
  }
  const blockList = id => D[id].map((x,i)=>block(x,i,id)).join('');
  const jump = (page,id,label) => '<a href="#'+page+'?at='+id+'">'+label+'</a>';
  const openTopics=new Set();
  function topics(page,items,primary='') {
    if (!items) return '';
    const label=t('Jump to a topic','מעבר לנושא');
    return '<div class="jump">'+primary+
      '<button type="button" id="showTopics" aria-controls="topicList" aria-expanded="'+openTopics.has(page)+'">'+label+'</button>'+
      '<div id="topicList">'+items+'</div></div>';
  }
  function outlook(id) {
    const quality=id==='quality';
    const title=quality?t('Can earnings endure?','האם ניתן להתמיד ברווחים?'):t('What will drive growth?','מה יניע את הצמיחה?');
    const lead=quality?
      t('Business quality concerns sustainable earnings, reinvestment and resilience. The early-warning test asks a separate question about a change in operating margin.',
        'איכות העסק נבחנת לפי הרווחים שאפשר לשמר, ההשקעה מחדש והעמידות. בדיקת ההתרעות המוקדמות עוסקת בנפרד בשינוי בשיעור הרווח התפעולי.'):
      t('Check the horizon, units and denominator for each forecast. A correct direction can still leave a large error in the size of the change.',
        'בכל תחזית יש לבדוק את התקופה, היחידות והמכנה. גם כשהכיוון נכון, הטעות בגודל השינוי יכולה להיות גדולה.');
    const jumpLinks=D[id].map((x,i)=>jump(id,id+'-'+i,s(x.title))).join('');
    return '<div class="seq"><h1>'+title+'</h1><p class="lead">'+lead+'</p></div>'+
      (D[id].length>1?topics(id,jumpLinks):'')+blockList(id)+
      '<div class="quick"><a href="#studies">'+t('Read company cases','ניתוח חברות')+'</a><a href="#validation">'+t('Check methods and sources','עיון בשיטות ובמקורות')+'</a></div>';
  }
  function validation() {
    const next=t('Cycle 19','סבב 19'), library=t('Files and independent review','קבצים ובדיקה בלתי תלויה');
    return '<div class="seq"><h1>'+t('How reliable is the evidence?','מה מידת האמינות של הראיות?')+'</h1>'+
      '<p class="lead">'+t('These are historical reconstructions. The 2,111 pending forecasts remain open. This research provides no new prospective grades.',
      'זהו שחזור היסטורי. כל 2,111 התחזיות הממתינות נשארו פתוחות. מחקר זה לא מוסיף בדיקות של תחזיות שניתנו מראש.')+'</p></div>'+
      topics('validation',D.methods.map((x,i)=>jump('validation','methods-'+i,s(x.title))).join(''),
        jump('validation','files',library)+jump('validation','next',next))+blockList('methods')+
      '<section class="stack" id="next" tabindex="-1"><h2>'+next+'</h2>'+blockList('recommendations')+'</section>'+
      '<section class="panel seq" id="files" tabindex="-1"><h2>'+library+'</h2><p class="meta">'+
      t('The report works offline. Local links require the complete research folder. Online sources open in a new tab.',
        'הדוח פועל גם ללא חיבור לרשת. קישורים מקומיים דורשים את תיקיית המחקר המלאה. מקורות מקוונים נפתחים בלשונית חדשה.')+'</p>'+
      '<div class="file-grid">'+D.files.map(x=>link(x,true)).join('')+'</div></section>';
  }

  const navLabels=()=>({
    results:t('Findings','ממצאים'), companies:t('Predictions','תחזיות'),
    factors:t('Indicators','סימני אזהרה'), studies:t('Case studies','ניתוח חברות'),
    quality:t('Business quality','איכות העסק'), growth:t('Growth','צמיחה'),
    validation:t('Methods & files','שיטות וקבצים')
  });
  const pages={results,companies,factors,studies,quality:()=>outlook('quality'),growth:()=>outlook('growth'),validation};
  function resizeTables() {
    mirrorChoices();
    for (const e of $$('.scroll')) {
      if (!e.clientWidth) continue;
      const wide=e.scrollWidth>e.clientWidth+1;
      e.classList.toggle('wide',wide);
      if (wide) e.tabIndex=0;
      else e.removeAttribute('tabindex');
    }
  }
  function renderList() {
    switch(main.dataset.page) {
      case 'companies':casesList();break;
      case 'factors':catalogue('factors');break;
      case 'studies':catalogue('stories');break;
    }
  }
  function restoreOpen(ids) {
    for (const e of $$('details',main)) e.open=ids.has(e.id);
    updateExpand();
  }
  const opened = () => new Set($$('details[open]',main).map(x=>x.id));
  function redraw(focus='',keepOpen=false) {
    const ids=keepOpen?opened():null;
    const key=main.dataset.page;
    main.innerHTML=pages[key]();
    if ($('#reset')) $('#reset').textContent=t('Reset filters','איפוס מסננים');
    renderList();
    if (ids) restoreOpen(ids);
    resizeTables();
    if (focus) document.getElementById(focus)?.focus({preventScroll:true});
  }
  function render(key,languageChange=false) {
    document.documentElement.lang=lang;
    document.documentElement.dir=t('ltr','rtl');
    $('#skip').textContent=t('Skip to report','דילוג לדוח');
    $('#language').lang=t('he','en');
    $('#language').textContent=t('עברית','English');
    $('#name').innerHTML=t('Company Outlook','תחזית לחברה')+'<span class="sep"> · </span><em>'+t('Cycle 18','סבב 18')+'</em>';
    const published=D.date||'2026-12-15';
    $('#published').dateTime=published;
    $('#published').textContent=published.split('-').reverse().join('/');
    const sections=navLabels();
    document.title=sections[key]+' · '+$('#name').textContent;
    $('nav').setAttribute('aria-label',t('Report sections','פרקי הדוח'));
    $('nav').innerHTML=Object.entries(sections).map(([id,label])=>'<a href="#'+id+'"'+
      (key===id?' aria-current="page"':'')+'>'+label+'</a>').join('');
    $('footer .wrap').innerHTML='<span>'+date(published)+' · '+t('Local historical research. Source links open in a new tab.','מחקר היסטורי מקומי. קישורים למקורות נפתחים בלשונית חדשה.')+
      '</span><a href="#validation?at=files">'+t('Research files','קובצי המחקר')+'</a>';
    main.dataset.page=key;
    redraw(languageChange?'language':'',languageChange);
  }
  function route(initial=false) {
    const [route,query]=location.hash.slice(1).split('?');
    const params=new URLSearchParams(query), page=Object.hasOwn(pages,route)?route:'results';
    const g=Number(params.get('g'));
    if (params.has('g') && Number.isInteger(g) && g>=0 && g<D.groups.length) {
      if (page==='companies' && records(g).length) newCases(g,params.get('m')||'',params.get('r')||'',params.get('b')||'');
      if (page==='results') {
        state.group=g;
        state.measure='accuracy';
        state.pair=null;
      }
    }
    const entry=params.has('entry')?Number(params.get('entry')):null;
    if (panelFor.has(entry)) {
      const name=D.stories[entry].name;
      if (page==='companies' && panelFor.get(entry)===g) state.cases.query=name;
      if (page==='studies') Object.assign(state.stories,{query:name,category:'',sort:'research'});
    }
    if (initial || page!==main.dataset.page || !params.has('at')) render(page);
    const id=page==='results'&&params.has('g')?'comparison':params.get('at');
    const target=id&&/^(comparison|files|next|(?:methods|quality|growth)-\d+)$/.test(id)?document.getElementById(id):null;
    const article=page==='studies'&&panelFor.has(entry)?document.getElementById('story-'+entry):null;
    if (article) {
      article.open=true;
      $('summary',article).focus({preventScroll:true});
      article.scrollIntoView();
    } else if (target) {
      target.focus({preventScroll:true});
      target.scrollIntoView();
    } else if (!initial) {
      main.focus({preventScroll:true});
      window.scrollTo(0,0);
    }
  }
  function changed(e) {
    const {id,value}=e.target, key=main.dataset.page;
    if (id==='query' || !id) return;
    if (key==='results') {
      if (id==='candidate'||id==='reference') {
        state.pair[id==='candidate'?'a':'b']=value;
        $('#shifts').innerHTML=pairPanel(state.group);
        document.getElementById(id).focus({preventScroll:true});
      } else if (id==='measure') {
        state.measure=value;
        const expanded=$('#ledger')?.open;
        $('#chart').innerHTML=plot(D.groups[state.group],state.group,value);
        if (expanded && $('#ledger')) $('#ledger').open=true;
      } else if (id==='group') {
        state.group=Number(value);
        state.pair=null;
        redraw(id);
      }
    } else if (key==='companies') {
      const p=state.cases;
      p.page=0;
      if (id==='caseGroup') {
        newCases(Number(value));
        redraw(id);
      } else {
        p[id]=value;
        if (id==='method'||id==='compare') redraw(id);
        else casesList();
      }
    } else if (key==='studies'||key==='factors') {
      state[key==='studies'?'stories':key][id]=value;
      renderList();
    }
    resizeTables();
  }
  function click(e) {
    const button=e.target.closest('button');
    if (!button) return;
    const page=main.dataset.page, p=state.cases;
    if (button.id==='showTopics') {
      if (openTopics.has(page)) openTopics.delete(page);
      else openTopics.add(page);
      button.setAttribute('aria-expanded',String(openTopics.has(page)));
    } else if (button.id==='reset') {
      if (page==='companies') newCases(p.group);
      else if (page==='studies'||page==='factors') Object.assign(state[page==='studies'?'stories':page],{query:'',sort:'research',category:'',tested:''});
      redraw('query');
    } else if (button.id==='expand') {
      const all=$$('#records details'), expand=all.some(el=>!el.open);
      for (const el of all) el.open=expand;
      updateExpand();
    } else if (button.dataset.result) {
      p.result=p.result===button.dataset.result?'':button.dataset.result;
      p.page=0;
      $('#result').value=p.result;
      casesList();
      $('[data-result="'+button.dataset.result+'"]')?.focus({preventScroll:true});
    } else if ((button.id==='prev'||button.id==='next') && !button.disabled) {
      p.page+=button.id==='next'?1:-1;
      casesList();
      const first=$('#records summary');
      first?.focus({preventScroll:true});
      $('#count').scrollIntoView({block:'start'});
    }
    resizeTables();
  }
  function boot() {
    if (!D?.groups?.length||!Array.isArray(D.cases)) throw Error('No study');
    D.cases.forEach((c,i)=>{
      const g=c.group??0;
      if (!indexed.has(g)) indexed.set(g,[]);
      indexed.get(g).push({...c,_index:i});
    });
    for (const k of ['stories','factors']) D[k]=D[k].map((x,i)=>({...x,_index:i}));
    connectStories();
    state.cases.group=indexed.keys().next().value??0;
    route(true);
    $('#skip').addEventListener('click',e=>{e.preventDefault();main.focus();});
    $('#language').addEventListener('click',()=>{
      lang=t('he','en');
      const url=new URL(location.href);
      if (lang==='he') url.searchParams.set('lang',lang); else url.searchParams.delete('lang');
      try { history.replaceState(null,'',url); } catch { /* local file policies can block a query change */ }
      render(main.dataset.page,true);
    });
    main.addEventListener('input',e=>{
      if (e.target.id!=='query') return;
      const page=main.dataset.page;
      state[page==='studies'?'stories':page==='companies'?'cases':page].query=e.target.value;
      if (page==='companies') state.cases.page=0;
      renderList();
      resizeTables();
    });
    main.addEventListener('change',changed);
    main.addEventListener('click',click);
    document.addEventListener('click',e=>{
      const a=e.target.closest('a');
      if (a && a.hash && a.getAttribute('href')===location.hash && !e.ctrlKey && !e.metaKey && !e.shiftKey && a.id!=='skip') {
        e.preventDefault();
        route();
      }
    });
    let frame;
    const resized=()=>{
      if (!frame) frame=requestAnimationFrame(()=>{frame=null;resizeTables();updateExpand();});
    };
    main.addEventListener('toggle',resized,true);
    window.addEventListener('resize',resized);
    window.addEventListener('hashchange',()=>route());
    let before;
    window.addEventListener('beforeprint',()=>{before=opened();for(const d of $$('details',main)) d.open=true;});
    window.addEventListener('afterprint',()=>{if(before) restoreOpen(before);});
  }
  try { boot(); } catch {
    document.documentElement.lang=lang; document.documentElement.dir=t('ltr','rtl');
    $('header').hidden=true;
    main.innerHTML='<section class="panel flow" role="alert"><h1>'+t('The study could not open','לא ניתן לפתוח את המחקר')+'</h1><p>'+
      t('Open index.html with data.js, report.js and style.css together in the report folder. If you have the single-file version, use the original copy.',
        'פתחו את index.html לצד הקבצים data.js, report.js ו־style.css בתיקיית הדוח. אם ברשותכם גרסה בקובץ אחד, השתמשו בעותק המקורי.')+
      '</p><button id="retry">'+t('Try again','ניסיון חוזר')+'</button></section>';
    $('#retry').addEventListener('click',()=>location.reload());
  }
})();
