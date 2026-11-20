/* Historical ranges load only for the market detail being read. */
const bannerHistoryView={cache:new Map(),requests:new Set(),owner:null,generation:0,timer:null};
function bannerHistoryDate(value) {
  const match=/^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value || ""));
  return match?`${match[3]}/${match[2]}/${match[1]}`:"";
}
function resetBannerHistory({repaint=true}={}) {
  const view=bannerHistoryView;
  clearTimeout(view.timer);view.generation++;
  for(const request of view.requests)request.abort();
  view.requests=new Set();view.cache.clear();view.owner=currentUser()?.id;
  if(repaint)refreshActiveBannerHistory();
}
function refreshActiveBannerHistory() {
  const detail=$("marketQuoteDetail");
  if(!detail || detail.hidden || !state.marketDetailKey)return;
  const card=Array.from($("bannerItems").querySelectorAll(".ticker-card")).find(row=>row.getAttribute("data-banner-key")===state.marketDetailKey);
  if(card)renderMarketQuoteDetail(card);
}
function bannerHistoryMarkup(item,entry) {
  const heading=`<h3 class="ticker-history-heading">${esc(t("Historical price ranges"))}</h3>`;
  if(!entry || entry.phase==="loading")return heading+`<p class="ticker-history-status" role="status">${esc(t("Loading historical ranges…"))}</p>`;
  const data=entry.data;
  if(entry.phase==="failed" || !data || !Array.isArray(data.windows))return heading+`<p class="ticker-history-status" role="status">${esc(t("Historical ranges unavailable. Use Refresh to retry."))}</p>`;
  const basis=t(({daily_high_low:"Daily highs and lows",daily_close:"Daily closing prices",daily_reference:"Daily reference rates"})[data.basis] || "Historical observations");
  const pair=String(item.symbol || "").toUpperCase().split("/");
  const unit=item.type==="fx" && pair.length===2?`${currencyDisplayLabel(pair[1])} ${t("per 1")} ${currencyDisplayLabel(pair[0])}`:state.language==="he"?data.unit_he || data.unit:data.unit;
  const currency=data.quote_unit==="index_points"?"":currencySymbol(data.currency || "");
  const price=value=>`${currency?`${currency} `:""}${fmt(value,item.type==="fx"?4:2)}`;
  const rows=[1,3,5].map(years=>{
    const window=data.windows.find(row=>row.years===years);
    const valid=window && ["ready","partial"].includes(window.status) && Number.isFinite(window.low) && Number.isFinite(window.high) && window.low<=window.high && (item.type!=="fx" || window.low>0);
    const coverage=window?.status==="partial"?`<small class="ticker-history-period-status">${esc(t("Partial history"))}${window.observed_start && window.observed_end?` · <bdi>${esc(bannerHistoryDate(window.observed_start))}–${esc(bannerHistoryDate(window.observed_end))}</bdi>`:""}</small>`:"";
    const low=valid?`<bdi dir="ltr">${esc(price(window.low))}</bdi>${window.low_date?`<small><bdi>${esc(bannerHistoryDate(window.low_date))}</bdi></small>`:""}`:esc(t("Unavailable"));
    const high=valid?`<bdi dir="ltr">${esc(price(window.high))}</bdi>${window.high_date?`<small><bdi>${esc(bannerHistoryDate(window.high_date))}</bdi></small>`:""}`:esc(t("Unavailable"));
    return `<tr><th scope="row">${esc(t(`${years} ${years===1?"year":"years"}`))}${coverage}</th><td>${low}</td><td>${high}</td></tr>`;
  }).join("");
  const source=data.source?`${t("Source")}: ${typeof providerDisplayName === "function"?providerDisplayName(data.source):data.source}`:"";
  const observed=data.latest_observation?`${t("History through")}: ${bannerHistoryDate(data.latest_observation)}`:"";
  const cutoff=data.as_of?`${t("Range cutoff")}: ${bannerHistoryDate(data.as_of)}`:"";
  const futures=data.futures_continuation?`<p class="ticker-history-note">${esc(t("Futures history combines successive contracts; it is not one fixed-expiry contract or a spot price."))}</p>`:"";
  const unavailable=data.status==="unavailable"?`<p class="ticker-history-status">${esc(t("Historical ranges unavailable. Use Refresh to retry."))}</p>`:"";
  const saved=data.data_status==="saved"?`<p class="ticker-history-status">${esc(t("Saved history; current data unavailable"))}</p>`:"";
  return heading+`<table class="ticker-history-table"><caption>${esc([basis,unit].filter(Boolean).join(" · "))}</caption><thead><tr><th scope="col">${esc(t("Period"))}</th><th scope="col">${esc(t("Low"))}</th><th scope="col">${esc(t("High"))}</th></tr></thead><tbody>${rows}</tbody></table><p class="ticker-history-note">${esc(t("Ranges use available daily observations."))}</p><p class="ticker-history-note">${esc([source,observed,cutoff].filter(Boolean).join(" · "))}</p>${futures}${saved}${unavailable}`;
}
function renderMarketQuoteDetail(card) {
  const detail=$("marketQuoteDetail"),key=card?.getAttribute("data-banner-key");
  if(!detail || !key)return;
  const item=(state.bannerResolvedItems || []).find(row=>bannerItemIdentity(row)===key);
  if(!item)return;
  const view=bannerHistoryView;
  if(view.owner!==currentUser()?.id)resetBannerHistory({repaint:false});
  let entry=view.cache.get(key);
  if(entry && entry.phase!=="loading" && entry.expires<=Date.now()){view.cache.delete(key);entry=null;}
  const html=`<div class="ticker-detail-summary">${esc(card.title)}</div>${bannerHistoryMarkup(item,entry)}`;
  if(detail.innerHTML!==html)detail.innerHTML=html;
  card.setAttribute("aria-details","marketQuoteDetail");
  const panel=card.closest(".ticker-panel"),bounds=panel?.getBoundingClientRect();
  if(bounds) {
    detail.style.insetInlineStart="auto";detail.style.insetInlineEnd="auto";
    detail.style.left=`${Math.max(7,Math.min(card.getBoundingClientRect().left-bounds.left,bounds.width-detail.offsetWidth-7))}px`;
    detail.style.maxHeight=`${Math.max(70,Math.min(340,innerHeight*.45,innerHeight-bounds.bottom-8))}px`;
  }
  if(!entry) {
    clearTimeout(view.timer);
    const owner=currentUser()?.id,generation=view.generation;
    view.timer=setTimeout(()=>{
      if(owner===currentUser()?.id && generation===view.generation && state.marketDetailKey===key && !detail.hidden)loadBannerHistory(item);
    },150);
  }
}
async function loadBannerHistory(item) {
  const view=bannerHistoryView,key=bannerItemIdentity(item),current=view.cache.get(key);
  if(current && (current.phase==="loading" || current.expires>Date.now()) || view.requests.size>=2)return;
  const controller=new AbortController(),requests=view.requests,generation=view.generation,owner=currentUser()?.id;
  const entry={phase:"loading",data:null,expires:0};view.cache.set(key,entry);requests.add(controller);
  refreshActiveBannerHistory();
  let timer;
  const cancelled=new Promise((_,reject)=>{
    controller.signal.addEventListener("abort",()=>reject(new Error("Historical range request cancelled or timed out")),{once:true});
    timer=setTimeout(()=>controller.abort(),25_000);
  });
  try {
    const [type,symbol]=JSON.parse(key);
    const data=await Promise.race([api(`/api/banner/history?type=${encodeURIComponent(type)}&symbol=${encodeURIComponent(symbol)}`,{signal:controller.signal}),cancelled]);
    if(generation!==view.generation || owner!==currentUser()?.id || view.cache.get(key)!==entry)return;
    if(!data || bannerItemIdentity(data)!==key || !Array.isArray(data.windows))throw new Error("Historical range identity mismatch");
    entry.phase="ready";entry.data=data;entry.expires=Date.now()+300_000;
  } catch(error) {
    if(generation!==view.generation || owner!==currentUser()?.id || view.cache.get(key)!==entry)return;
    entry.phase="failed";entry.expires=Date.now()+30_000;
  } finally {
    clearTimeout(timer);requests.delete(controller);
    if(generation===view.generation && owner===currentUser()?.id)refreshActiveBannerHistory();
  }
}
