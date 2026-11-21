/* Scoped conversations use the existing assistant. Suggestions only fill reviewable forms. */
function riskChatKey(context) {
  if (!context) return "";
  return JSON.stringify([context.kind,context.account_id || "",context.security_key || "",context.scenario || "",context.as_of,context.base_currency,context.selection?.threshold_pct,context.selection?.horizon_days,context.selection?.loss_definition]);
}
function riskChatSelectionMatches(context) {
  const selection=financialRiskSelection();
  return ["threshold_pct","horizon_days","loss_definition"].every(key=>selection[key]===context.selection?.[key]);
}
function riskChatContext(ui=assistantUi()) {return ui.pendingRiskContext || ui.chat?.risk_context || null;}
function riskChatLabel(context) {
  const labels={severe:"Supported severe scenarios",historical:"Historical downside",exposure:"Exposure and concentration",security:"Security market, credit and liquidity exposure",company:"Company and security evidence",funding:"Account funding",stress:"Existing instantaneous stress loss"};
  return context?.scenario && context.kind==="severe"?financialScenarioLabel(context.scenario):t(labels[context?.kind] || "Financial risk");
}
function riskChatTitle(context) {
  let scope="";
  try {scope=JSON.parse(context.summary || "{}").scope_label || "";} catch (_) { /* Older context. */ }
  return [riskChatLabel(context),scope].filter(Boolean).join(" · ");
}
function riskChatButton(kind,{account="",security="",scenario="",label=""}={}) {
  return `<button type="button" class="secondary compact-button" data-risk-chat="${esc(kind)}" data-risk-account="${esc(account)}" data-risk-security="${esc(security)}" data-risk-scenario="${esc(scenario)}" aria-label="${esc(assistantText("Ask AI about {risk}",{risk:label || riskChatLabel({kind,scenario})}))}">${esc(t("Ask AI"))}</button>`;
}
function mountRiskChatActions() {
  const view=financialRiskView,root=$("financialRiskResults");if(!view.assessment || !root)return;
  for(const heading of root.querySelectorAll("h3")) {
    const kind=({[t("Historical downside")]:"historical",[t("Exposure and concentration")]:"exposure",[t("Security market, credit and liquidity exposure")]:"security",[t("Account funding")]:"funding"})[heading.textContent];
    // Row-specific security/funding actions carry the exact instrument/account.
    if(kind && !["security","funding"].includes(kind))heading.insertAdjacentHTML("afterend",riskChatButton(kind,{account:view.account}));
  }
  const scenarioDetails=[...root.querySelectorAll("details")].find(d=>d.querySelector("summary")?.textContent===t("Supported severe scenarios"));
  if(scenarioDetails) {
    const rows=[...scenarioDetails.querySelectorAll("tbody tr")];
    const scenarios=view.assessment.severe.scenarios.filter(s=>s.complete).sort((a,b)=>b.loss-a.loss);
    rows.forEach((row,i)=>row.insertAdjacentHTML("beforeend",`<td>${riskChatButton("severe",{account:view.account,scenario:scenarios[i].name})}</td>`));
    scenarioDetails.querySelector("thead tr")?.insertAdjacentHTML("beforeend",`<th>${esc(t("Ask AI"))}</th>`);
    scenarioDetails.querySelector("summary").insertAdjacentHTML("afterend",riskChatButton("severe",{account:view.account}));
  }
  const stress=[...root.querySelectorAll("details")].find(d=>d.querySelector("summary")?.textContent===t("Existing instantaneous stress loss"));
  stress?.querySelector("summary")?.insertAdjacentHTML("afterend",riskChatButton("stress",{account:view.account}));
  const tables=[...root.querySelectorAll("table")];
  const securityTable=tables.find(table=>table.querySelector("th")?.textContent===t("Security"));
  if(securityTable){securityTable.querySelector("thead tr").insertAdjacentHTML("beforeend",`<th>${esc(t("Ask AI"))}</th>`);[...securityTable.querySelectorAll("tbody tr")].forEach((row,i)=>row.insertAdjacentHTML("beforeend",`<td>${riskChatButton("security",{account:view.account || view.assessment.securities[i].account_id,security:view.assessment.securities[i].security_key,label:view.assessment.securities[i].symbol})}</td>`));}
  const fundingTable=tables.find(table=>table.querySelector("th")?.textContent===t("Account"));
  if(fundingTable){fundingTable.querySelector("thead tr").insertAdjacentHTML("beforeend",`<th>${esc(t("Ask AI"))}</th>`);[...fundingTable.querySelectorAll("tbody tr")].forEach((row,i)=>row.insertAdjacentHTML("beforeend",`<td>${riskChatButton("funding",{account:view.assessment.funding[i].account_id})}</td>`));}
}
function makeRiskChatContext(button) {
  const view=financialRiskView,a=view.assessment,kind=button.dataset.riskChat;
  if(!a)return null;
  const context={kind,account_id:button.dataset.riskAccount || "",security_key:button.dataset.riskSecurity || "",scenario:button.dataset.riskScenario || "",as_of:a.as_of,base_currency:view.context.base_currency || state.baseCurrency,selection:{...financialRiskSelection()},summary:""};
  const evidence=view.security===context.security_key?view.evidence:null;
  const row=a.securities.find(s=>s.security_key===context.security_key && (!context.account_id || String(s.account_id)===context.account_id));
  const details=kind==="historical"?a.historical:kind==="funding"?a.funding.find(f=>f.account_id===context.account_id):kind==="security"?row:kind==="company"?{symbol:row?.symbol,company:evidence?.company,verification_status:evidence?.company?.verification_status}:kind==="severe"?{status:a.severe.status,scenario:a.severe.scenarios.find(s=>s.name===context.scenario)}:kind==="exposure"?a.exposures:{model:a.model,net_equity:a.net_equity};
  const account=view.context.accounts?.find(row=>String(row.id)===context.account_id);
  const scopeLabel=[row?.symbol || (context.security_key?financialRiskRegisteredSecurities().find(([key])=>key===context.security_key)?.[1]?.holding?.symbol:""),account?accountLabel(account):""].filter(Boolean).join(" · ");
  context.summary=JSON.stringify({scope_label:scopeLabel,model:a.model,gaps:(a.gaps || []).filter(g=>!context.security_key || g.security_key===context.security_key),displayed:details ?? null,unknown_rule:"Missing or stale evidence remains unknown. Display snapshot; verify current saved evidence."}).slice(0,4000);
  return context;
}
async function openRiskChat(context,opener) {
  const ui=assistantUi();
  if(ui.loading || ui.sending || ui.creating || ui.deleting){ui.status="The assistant is busy. Wait for the current question to finish.";renderAssistantChat();return;}
  saveAssistantDraft();
  const version=++ui.loadVersion;++ui.selectVersion;
  ui.chat=null;ui.pendingRiskContext=context;ui.riskDraftKey="risk:"+riskChatKey(context);
  const starter=t("Why is this unknown, and what information would help?");
  $("assistantPrompt").value=ui.drafts[ui.riskDraftKey] || starter;
  ui.loading=true;ui.selecting=true;ui.status="Preparing risk chat…";ui.retry="";ui.requestId="";ui.riskReview=null;
  openModal("assistantModal",opener,{skipAssistantLoad:true});
  const parent=opener?.closest?.(".modal:not([hidden])");
  if(parent && parent.id!=="assistantModal"){$("assistantModal").dataset.parentModalId=parent.id;parent.inert=true;parent.setAttribute("aria-hidden","true");}
  renderAssistantChat();
  const results=await Promise.allSettled([api("/api/assistant/chats"),api("/api/assistant/status")]);
  if(assistantUi()!==ui || version!==ui.loadVersion)return;
  const [history,service]=results;ui.loading=false;ui.selecting=false;
  ui.enabled=service.status==="fulfilled"?Boolean(service.value.enabled):null;
  if(history.status!=="fulfilled"){
    ui.enabled=null;ui.status="Could not load your chats. Retry to reconnect.";ui.retry="risk";ui.riskRetryContext=context;renderAssistantChat();return;
  }
  ui.chats=history.value.chats || [];ui.maxChats=history.value.max_chats || 10;
  const saved=ui.chats.find(c=>riskChatKey(c.risk_context)===riskChatKey(context));
  if(saved) {
    const pendingDraft=ui.drafts[ui.riskDraftKey] || $("assistantPrompt").value;
    if(pendingDraft && pendingDraft!==starter)ui.drafts[saved.id]=pendingDraft;
    await selectAssistantChat(saved.id);
    if(assistantUi()!==ui || version!==ui.loadVersion)return;
    if(ui.chat?.id!==saved.id || riskChatKey(ui.chat?.risk_context)!==riskChatKey(context)) {
      ui.enabled=null;ui.retry="risk";ui.riskRetryContext=context;renderAssistantChat();return;
    }
    delete ui.drafts["risk:"+riskChatKey(context)];
  }
  else {
    ui.chat=null;ui.pendingRiskContext=context;ui.riskDraftKey="risk:"+riskChatKey(context);
    $("assistantPrompt").value=ui.drafts[ui.riskDraftKey] || $("assistantPrompt").value || starter;
  }
  if(assistantUi()!==ui || version!==ui.loadVersion)return;
  if(service.status!=="fulfilled"){ui.status="Could not check the assistant connection. Retry to reconnect.";ui.retry="risk";ui.riskRetryContext=context;}
  else if(!ui.retry)ui.status="";
  renderAssistantChat();if(!$("assistantModal").hidden)$("assistantPrompt").focus({preventScroll:true});
}
function riskChatGuidance(context) {
  return t(context.kind==="historical"?"Historical gaps need dated saved price and matching FX histories. Use Prices and reload analysis; this chat cannot create missing history.":context.kind==="exposure" || context.kind==="stress"?"Use the security exposure and risk-input editors for issuer, sector, country, currency and fund look-through evidence, then reload analysis.":context.kind==="security"?"Company and contract facts can be reviewed here. Credit, duration and liquidity evidence use Review risk inputs; prices use Prices.":"Unknown values remain unknown until supported evidence is saved.");
}
function renderRiskChatContext() {
  const root=$("assistantRiskContext");if(!root)return;
  const ui=assistantUi(),c=riskChatContext(ui);root.hidden=!c;
  if(!c){root.innerHTML="";$("assistantRiskReview").hidden=true;return;}
  const account=financialRiskView.context?.accounts?.find(a=>String(a.id)===c.account_id);
  const security=financialRiskRegisteredSecurities().find(([key])=>key===c.security_key)?.[1]?.holding;
  root.innerHTML=`<p><strong>${esc(riskChatLabel(c))}</strong> · <bdi>${esc(c.account_id?(account?accountLabel(account):c.account_id):t("Total portfolio"))}</bdi>${c.security_key?` · <bdi>${esc(security?.symbol || c.security_key)}</bdi>`:""} · <bdi>${esc(formatDate(c.as_of))}</bdi> · ${esc(currencyDisplayLabel(c.base_currency))}</p><p class="section-note">${esc(t("AI suggestions are drafts, not verified facts."))} ${esc(t("Nothing is saved until you review and save the evidence form."))}</p><p class="section-note">${esc(riskChatGuidance(c))}</p><p class="section-note">${esc(t("Loss threshold (%)"))}: <bdi>${esc(c.selection.threshold_pct)}%</bdi> · ${esc(t("Period (calendar days)"))}: <bdi>${esc(c.selection.horizon_days)}</bdi> · ${esc(t(c.selection.loss_definition==="drawdown"?"Any time from the start":"At period end"))}</p><div class="risk-chat-actions"><button type="button" class="secondary compact-button" data-risk-chat-return>${esc(t("Return to risk"))}</button>${c.security_key || c.kind==="funding"?`<button type="button" class="secondary compact-button" data-risk-chat-fill ${canWrite()?"":"disabled"}>${esc(t("Fill information"))}</button>`:""}${c.kind==="funding"?`<button type="button" class="secondary compact-button" data-account-loans="${esc(c.account_id)}">${esc(t("Loans"))}</button>`:""}${c.security_key?`<button type="button" class="secondary compact-button" data-risk-chat-inputs>${esc(t("Review risk inputs"))}</button>`:""}</div>`;
  if(!ui.riskReview)$("assistantRiskReview").hidden=true;
}
function riskChatProposalHtml(message,index) {
  return message.role==="assistant" && message.risk_fields?.length?`<button type="button" class="secondary compact-button" data-risk-proposal="${index}" ${!canWrite() || assistantUi().sending?"disabled":""}>${esc(t("Review suggested information"))}</button>`:"";
}
async function riskChatTargetForm(context,{navigate=false}={}) {
  let view=financialRiskView;
  if(!view.context || view.assessment?.as_of!==context.as_of || state.baseCurrency!==context.base_currency || !riskChatSelectionMatches(context)) {
    assistantUi().status="The risk has changed. Open its current assessment before filling information.";renderAssistantChat();return null;
  }
  const match=view.account===context.account_id && (!context.security_key || view.security===context.security_key);
  if(!match) {
    if(!navigate){assistantUi().status="The risk has changed. Open its current assessment before filling information.";renderAssistantChat();return null;}
    const ui=assistantUi(),riskModal=$("financialRiskModal"),originalReturn=modalReturnFocus.get("financialRiskModal");
    closeModal($("assistantModal"));
    await openFinancialRisk(context.account_id,context.security_key,riskModal.querySelector("button[data-close]"));
    if(originalReturn)modalReturnFocus.set("financialRiskModal",originalReturn);
    if(assistantUi()!==ui)return null;
    openModal("assistantModal",$("financialRiskTitle"),{skipAssistantLoad:true});
    $("assistantModal").dataset.parentModalId="financialRiskModal";
    riskModal.inert=true;riskModal.setAttribute("aria-hidden","true");
    view=financialRiskView;
  }
  if(view.assessment?.as_of!==context.as_of || !riskChatSelectionMatches(context))return null;
  const form=context.kind==="funding"?$("financialFundingForm"):context.security_key?$("financialRiskEvidenceForm"):null;
  if(!form){assistantUi().status="No current evidence form is available. Reload the risk and retry.";renderAssistantChat();return null;}
  return form;
}
function riskChatFieldLabel(field) {return field.closest("label")?.querySelector("span")?.textContent || t("Field");}
async function reviewRiskChatProposal(index) {
  const ui=assistantUi(),context=riskChatContext(ui),message=ui.chat?.messages?.[index];if(!context || !canWrite() || ui.sending || ui.loading || !message?.risk_fields?.length)return;
  const form=await riskChatTargetForm(context,{navigate:true});if(!form || assistantUi()!==ui || riskChatKey(riskChatContext(ui))!==riskChatKey(context))return;
  const positionAccount=form.elements.namedItem("contract.margin_account_id")?.value || "";
  if(message.risk_fields.some(p=>p?.field?.startsWith("contract.")) && positionAccount!==(context.account_id || "")) {
    ui.status="The position account differs from this chat. Choose the matching position account before applying contract information.";renderAssistantChat();return;
  }
  const fields=message.risk_fields.flatMap(proposal=>{
    if(!proposal || typeof proposal.field!=="string" || typeof proposal.value!=="string")return [];
    const allowed=context.kind==="funding"?proposal.field.startsWith("funding."):["company","security"].includes(context.kind) && /^(company|contract)\./.test(proposal.field);
    const field=allowed && !["contract.kind","contract.margin_account_id","contract.underlying_key","contract.underlying_currency"].includes(proposal.field)?form.elements.namedItem(proposal.field):null;
    if(!field || field.disabled || field.closest("fieldset[disabled]") || field.closest("label")?.hidden || field.type==="hidden" || proposal.value.length>2000)return [];
    if(field.tagName==="SELECT" && ![...field.options].some(o=>o.value===proposal.value && !o.disabled))return [];
    if(field.type==="number" && (proposal.value.trim()==="" || !Number.isFinite(Number(proposal.value))))return [];
    if(field.classList.contains("date-field") && !parseDateInput(proposal.value))return [];
    return [{field,oldValue:field.value,value:proposal.value,label:riskChatFieldLabel(field),oldDisplay:field.tagName==="SELECT"?field.selectedOptions[0]?.textContent:field.value,display:field.tagName==="SELECT"?[...field.options].find(o=>o.value===proposal.value)?.textContent:proposal.value}];
  });
  if(!fields.length){ui.status="No editable information was suggested. Ask which fields and dated evidence are needed.";renderAssistantChat();return;}
  ui.riskReview={contextKey:riskChatKey(context),form,fields,positionAccount};
  const root=$("assistantRiskReview");root.hidden=false;
  root.innerHTML=`<h4 tabindex="-1">${esc(t("Suggested information"))}</h4><p>${esc(t("Select the fields to copy into the evidence form."))}</p><div class="risk-chat-review" role="region" tabindex="0" aria-label="${esc(t("Suggested information"))}"><table><thead><tr><th>${esc(t("Field"))}</th><th>${esc(t("Current value"))}</th><th>${esc(t("Proposed value"))}</th></tr></thead><tbody>${fields.map((p,i)=>`<tr><td><label><input type="checkbox" data-risk-field-index="${i}"> ${esc(p.label)}</label></td><td><bdi>${esc(p.oldDisplay || t("Unknown"))}</bdi></td><td><bdi>${esc(p.display)}</bdi></td></tr>`).join("")}</tbody></table></div><p class="section-note">${esc(t("Nothing is saved until you review and save the evidence form."))}</p><button type="button" class="secondary compact-button" data-risk-apply>${esc(t("Apply to form"))}</button><p id="assistantRiskReviewStatus" role="status"></p>`;
  root.querySelector("h4").focus({preventScroll:true});
}
function returnToRiskChatForm(form) {
  closeModal($("assistantModal"));
  if(!form)return;
  const details=form.closest("details");if(details)details.open=true;
  form.scrollIntoView({block:"start",behavior:"smooth"});
  form.querySelector("input:not(:disabled),select:not(:disabled),textarea:not(:disabled)")?.focus({preventScroll:true});
}
function applyRiskChatProposal() {
  const ui=assistantUi(),review=ui.riskReview;
  if(!review || !canWrite() || ui.sending || review.contextKey!==riskChatKey(riskChatContext(ui)) || !review.form.isConnected || financialRiskView.saving || financialRiskView.fundingSaving || !riskChatSelectionMatches(riskChatContext(ui)))return;
  const selected=[...$("assistantRiskReview").querySelectorAll("[data-risk-field-index]:checked")].map(n=>review.fields[Number(n.dataset.riskFieldIndex)]).filter(Boolean);
  if(!selected.length){$("assistantRiskReviewStatus").textContent=t("Select at least one field.");return;}
  if(selected.some(p=>p.field.name?.startsWith("contract.")) && (review.form.elements.namedItem("contract.margin_account_id")?.value || "")!==review.positionAccount){$("assistantRiskReviewStatus").textContent=t("The position account differs from this chat. Choose the matching position account before applying contract information.");return;}
  if(selected.some(p=>!p.field.isConnected || p.field.disabled || p.field.value!==p.oldValue)){$("assistantRiskReviewStatus").textContent=t("The risk has changed. Open its current assessment before filling information.");return;}
  for(const p of selected)p.field.value=p.value;
  for(const p of selected){p.field.dispatchEvent(new Event("input",{bubbles:true}));p.field.dispatchEvent(new Event("change",{bubbles:true}));}
  ui.riskReview=null;
  returnToRiskChatForm(review.form);
  const status=review.form.id==="financialFundingForm"?$("financialFundingStatus"):$("financialRiskEvidenceStatus");
  if(status)status.textContent=t("Selected fields are ready for review in the evidence form. Save there to use them.");
}
document.addEventListener("click",async event=>{
  const button=event.target.closest("[data-risk-chat]");if(button){const c=makeRiskChatContext(button);if(c)await openRiskChat(c,button);}
  const review=event.target.closest("[data-risk-proposal]");if(review)await reviewRiskChatProposal(Number(review.dataset.riskProposal));
  if(event.target.closest("[data-risk-apply]"))applyRiskChatProposal();
  if(event.target.closest("[data-risk-chat-return]"))closeModal($("assistantModal"));
  if(event.target.closest("[data-risk-chat-inputs]")) {
    const c=riskChatContext();if(!c?.security_key)return;
    closeModal($("assistantModal"));
    window.openStressRiskInputs?.({security_key:c.security_key},$("financialRiskTitle"));
  }
  if(event.target.closest("[data-risk-chat-fill]")) {
    const c=riskChatContext();if(!c)return;
    if(!c.security_key && c.kind!=="funding") {closeModal($("assistantModal"));$("financialRiskEvidence")?.scrollIntoView({block:"start"});return;}
    const form=await riskChatTargetForm(c,{navigate:true});if(form)returnToRiskChatForm(form);
  }
});
