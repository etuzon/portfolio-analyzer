/* Curated suggestions are local after one authenticated catalog read. */
const bannerInstrumentView={items:[],loaded:false,loading:false,error:false,open:false,active:-1,options:[],selected:null,type:"fx",request:0};
function bannerInstrumentTypeLabel(type) {return t(({fx:"Currency",index:"Index",commodity:"Commodity",quote:"Security price"})[type] || "Security price");}
function bannerInstrumentName(row) {return state.language==="he"?row.label_he || row.label:row.label;}
function bannerInstrumentDescription(row) {return state.language==="he"?row.description_he || "":row.description || "";}
function bannerInstrumentNormalize(value) {return String(value || "").normalize("NFKC").toLocaleLowerCase().replace(/[\s\-–_'"׳״^./]+/g,"");}
function bannerInstrumentMatches(row,query) {
  const needle=bannerInstrumentNormalize(query);
  return !needle || [row.symbol,row.label,row.label_he,...(row.aliases || [])].some(value=>bannerInstrumentNormalize(value).includes(needle));
}
function bannerInstrumentRow(item) {return bannerInstrumentView.items.find(row=>row.type===item.type && row.symbol===item.symbol);}
function bannerDisplayLabel(item) {
  const row=bannerInstrumentRow(item);
  return row && [row.label,row.label_he,row.symbol].includes(item.label)?bannerInstrumentName(row):item.label || item.symbol;
}
function bannerInstrumentUnit(item) {
  if(item.type==="index" || item.quote_unit==="index_points")return t("points");
  const row=bannerInstrumentRow(item);
  return state.language==="he"?item.unit_he || row?.unit_he || "":item.unit || row?.unit || "";
}
function bannerQuoteDate(value) {
  const date=new Date(typeof value==="number" && value<1e12?value*1000:value);
  return Number.isFinite(date.getTime())?new Intl.DateTimeFormat("en-GB",{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"}).format(date):"";
}
function bannerQuoteIsStale(item) {const statuses=Object.values(item.status || {});return !statuses.includes("ok") && statuses.some(status=>/\bstale\b/i.test(String(status)));}
function bannerInstrumentCustomSymbol(value,type) {
  const symbol=String(value || "").trim();
  return type==="fx"?/^[A-Za-z]{3}\/[A-Za-z]{3}$/.test(symbol):/^[A-Za-z0-9^=._/-]{1,80}$/.test(symbol);
}
function bannerInstrumentStatus(message="") {if($("bannerFormStatus"))$("bannerFormStatus").textContent=t(message);}
function closeBannerInstrumentOptions() {
  const ui=bannerInstrumentView;ui.open=false;ui.active=-1;
  $("bannerInstrumentOptions").hidden=true;$("bannerSymbol").setAttribute("aria-expanded","false");$("bannerSymbol").removeAttribute("aria-activedescendant");
}
function renderBannerInstrumentOptions({open=bannerInstrumentView.open}={}) {
  const ui=bannerInstrumentView,input=$("bannerSymbol");if(!input)return;
  const type=$("bannerType").value,query=input.value.trim();
  const matches=ui.items.filter(row=>row.type===type && bannerInstrumentMatches(row,query));
  ui.options=matches.slice(0,60).map(row=>({row}));
  const exact=matches.some(row=>[row.symbol,row.label,row.label_he,...(row.aliases || [])].some(value=>bannerInstrumentNormalize(value)===bannerInstrumentNormalize(query)));
  if(query && !exact && bannerInstrumentCustomSymbol(query,type))ui.options.push({custom:true,symbol:query.toUpperCase()});
  ui.active=ui.active<ui.options.length?ui.active:-1;ui.open=open;
  const list=$("bannerInstrumentOptions");list.hidden=!open;input.setAttribute("aria-expanded",String(open));input.removeAttribute("aria-activedescendant");
  const empty=ui.loading?"Loading instrument suggestions…":ui.error?"Suggestions are unavailable. Retry or use an explicit custom symbol.":type==="quote"?"Type a security symbol, then choose Use custom symbol.":type==="index"?"No matching indexes.":type==="commodity"?"No matching commodities.":"No matching currency pairs.";
  list.innerHTML=ui.options.length?ui.options.map((option,index)=>{
    const name=option.custom?assistantText("Use custom symbol: {symbol}",{symbol:option.symbol}):bannerInstrumentName(option.row);
    const description=option.custom?t("Custom symbols depend on the configured data providers."):bannerInstrumentDescription(option.row);
    return `<button type="button" role="option" tabindex="-1" id="bannerInstrumentOption${index}" class="banner-instrument-option" data-banner-option="${index}" aria-selected="${index===ui.active}"><span data-i18n-skip dir="auto">${esc(name)}</span><small dir="ltr">${esc(option.custom?option.symbol:option.row.symbol)}</small>${description?`<span class="banner-instrument-option-detail">${esc(description)}</span>`:""}</button>`;
  }).join(""):`<p class="section-note">${esc(t(empty))}</p>`;
  if(open && ui.active>=0)input.setAttribute("aria-activedescendant",`bannerInstrumentOption${ui.active}`);
  const hint=$("bannerInstrumentHint");
  if(ui.loading)hint.textContent=t("Loading instrument suggestions…");
  else if(ui.error)hint.innerHTML=`${esc(t("Suggestions are unavailable. Retry or use an explicit custom symbol."))} <button type="button" class="secondary compact-button" data-banner-catalog-retry>${esc(t("Retry"))}</button>`;
  else if(ui.selected && input.value===ui.selected.display)hint.textContent=ui.selected.row?bannerInstrumentDescription(ui.selected.row):t("Custom symbols depend on the configured data providers.");
  else hint.textContent=t(type==="quote"?"Type a security symbol, then choose Use custom symbol.":"Search by name or symbol in English or Hebrew.");
}
async function loadBannerInstrumentCatalog({retry=false}={}) {
  const ui=bannerInstrumentView;if(ui.loading || ui.loaded && !retry)return;
  ui.loading=true;ui.error=false;const request=++ui.request;
  if($("bannerSymbol"))renderBannerInstrumentOptions();
  try {
    const data=await api("/api/banner/catalog");
    if(request!==ui.request)return;
    if(!Array.isArray(data.items))throw new Error("Invalid catalog");
    ui.items=data.items.filter(row=>row && ["fx","index","commodity","quote"].includes(row.type) && typeof row.symbol==="string" && typeof row.label==="string");ui.loaded=true;
  } catch (_) {if(request===ui.request)ui.error=true;}
  finally {
    if(request===ui.request){ui.loading=false;if($("bannerSymbol"))renderBannerInstrumentOptions();if(typeof renderBannerSettings==="function")renderBannerSettings();if(state.bannerResolvedItems)renderBanner(state.bannerResolvedItems);}
  }
}
function prepareBannerInstrumentPicker() {
  const ui=bannerInstrumentView;if(!$("bannerSymbol"))return;
  if(ui.type!==$("bannerType").value){ui.type=$("bannerType").value;ui.selected=null;$("bannerSymbol").value="";ui.active=-1;}
  if(ui.selected?.row){ui.selected.display=bannerInstrumentName(ui.selected.row);$("bannerSymbol").value=ui.selected.display;}
  renderBannerInstrumentOptions();
  if(!ui.loaded && !ui.loading && !ui.error)loadBannerInstrumentCatalog();
}
function chooseBannerInstrument(index) {
  const ui=bannerInstrumentView,option=ui.options[index];if(!option)return;
  ui.selected=option.custom?{symbol:option.symbol,type:$("bannerType").value,display:option.symbol}:{row:option.row,symbol:option.row.symbol,type:option.row.type,display:bannerInstrumentName(option.row)};
  $("bannerSymbol").value=ui.selected.display;bannerInstrumentStatus();closeBannerInstrumentOptions();renderBannerInstrumentOptions();$("bannerSymbol").focus({preventScroll:true});
  // Focus opens suggestions for typing; accepting a choice closes them again.
  closeBannerInstrumentOptions();
}
function bannerInstrumentDraft() {
  const ui=bannerInstrumentView,selected=ui.selected,type=$("bannerType").value;
  if(!selected || selected.type!==type || selected.display!==$("bannerSymbol").value){bannerInstrumentStatus("Choose a listed instrument or select Use custom symbol before adding.");$("bannerSymbol").focus();return null;}
  const items=state.bannerItems || [];
  if(items.length>=24){bannerInstrumentStatus("The banner supports up to 24 instruments. Remove one before adding another.");return null;}
  if(items.some(item=>item.type===type && String(item.symbol).toUpperCase()===selected.symbol.toUpperCase())){bannerInstrumentStatus("This instrument is already in the banner.");return null;}
  return {type,symbol:selected.symbol,label:$("bannerLabel").value.trim() || selected.row?.label || selected.symbol};
}
function resetBannerInstrumentPicker() {bannerInstrumentView.selected=null;bannerInstrumentView.active=-1;$("bannerSymbol").value="";closeBannerInstrumentOptions();renderBannerInstrumentOptions();}
document.addEventListener("input",event=>{
  if(event.target.id!=="bannerSymbol")return;
  bannerInstrumentView.selected=null;bannerInstrumentView.active=-1;bannerInstrumentStatus();renderBannerInstrumentOptions({open:true});
});
document.addEventListener("change",event=>{
  if(event.target.id!=="bannerType")return;
  bannerInstrumentView.type=event.target.value;bannerInstrumentStatus();resetBannerInstrumentPicker();
});
document.addEventListener("focusin",event=>{if(event.target.id==="bannerSymbol")renderBannerInstrumentOptions({open:true});});
document.addEventListener("keydown",event=>{
  if(event.target.id!=="bannerSymbol")return;
  const ui=bannerInstrumentView;
  if(event.key==="Escape" && ui.open){event.preventDefault();event.stopImmediatePropagation();closeBannerInstrumentOptions();return;}
  if(event.key==="Tab"){closeBannerInstrumentOptions();return;}
  if(["ArrowDown","ArrowUp"].includes(event.key)) {
    event.preventDefault();event.stopImmediatePropagation();if(!ui.open)renderBannerInstrumentOptions({open:true});
    if(!ui.options.length)return;
    ui.active=event.key==="ArrowDown"?(ui.active+1)%ui.options.length:(ui.active<0?ui.options.length-1:(ui.active-1+ui.options.length)%ui.options.length);
    renderBannerInstrumentOptions({open:true});$(`bannerInstrumentOption${ui.active}`)?.scrollIntoView({block:"nearest"});
  }
  if(event.key==="Enter") {
    event.preventDefault();event.stopImmediatePropagation();
    if(ui.open && ui.active>=0)chooseBannerInstrument(ui.active);
    else if(!ui.open && ui.selected)$("addBannerItem").focus();
  }
});
document.addEventListener("mousedown",event=>{if(event.target.closest("[data-banner-option]"))event.preventDefault();});
document.addEventListener("click",event=>{
  const option=event.target.closest("[data-banner-option]");if(option){chooseBannerInstrument(Number(option.dataset.bannerOption));return;}
  if(event.target.closest("[data-banner-catalog-retry]")){loadBannerInstrumentCatalog({retry:true});return;}
  if(event.target.closest("#bannerInstrumentToggle")){const open=!bannerInstrumentView.open;$("bannerSymbol").focus({preventScroll:true});bannerInstrumentView.active=-1;renderBannerInstrumentOptions({open});return;}
  if($("bannerSymbol") && !event.target.closest(".banner-instrument-picker"))closeBannerInstrumentOptions();
});
document.addEventListener("submit",event=>{if(event.target.id==="bannerAddForm"){event.preventDefault();addBannerItem();}});
