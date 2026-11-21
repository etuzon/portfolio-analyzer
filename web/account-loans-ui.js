/* Local loan records and scheduled ledger bookings; never instructs a bank. */
function emptyAccountLoansView(owner=""){return {owner,account:"",data:null,selected:"",detail:null,mode:"",draft:null,loading:false,detailLoading:false,busy:false,error:"",message:"",version:0,operation:0,historyPage:0};}
let accountLoansView=emptyAccountLoansView();
function resetAccountLoans(){accountLoansView=emptyAccountLoansView();$("accountLoansContent")?.replaceChildren();}
function loanToday(){
  const saved=accountLoansView.data?.as_of;
  if(saved && parseDateInput(saved))return parseDateInput(saved);
  const parts=new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Jerusalem",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
  const value=Object.fromEntries(parts.map(part=>[part.type,part.value]));return `${value.year}-${value.month}-${value.day}`;
}
function loanReveal(id){
  const node=$(id),card=$("accountLoansModal")?.querySelector(".modal-card");if(!node)return;
  if(card){const top=node.getBoundingClientRect().top-card.getBoundingClientRect().top+card.scrollTop-14;card.scrollTop=Math.max(0,top);}
  node.focus?.({preventScroll:true});
}
function loanText(value){return esc(t(value));}
function loanCanWrite(){return typeof canWrite==="function" && canWrite();}
function loanCurrencyDigits(currency){
  const accounts=accountLoansView.data?.accounts || state.localAccounts || [];
  const account=accounts.find(row=>row.currency===currency && Number.isInteger(row.loan_summary?.currency_digits));
  const detail=accountLoansView.detail?.currency===currency?accountLoansView.detail:null;
  const row=detail || accountLoansView.data?.items?.find(row=>row.currency===currency && Number.isInteger(row.currency_digits));
  const digits=account?.loan_summary?.currency_digits ?? row?.currency_digits;
  if(Number.isInteger(digits) && digits>=0 && digits<=4)return digits;
  try{return new Intl.NumberFormat("en",{style:"currency",currency}).resolvedOptions().maximumFractionDigits;}catch{return 2;}
}
function loanMoney(value,currency){return Number.isFinite(value)?money(value,currency,loanCurrencyDigits(currency)):t("Unknown");}
function loanAccount(id){return (accountLoansView.data?.accounts || state.localAccounts || []).find(row=>String(row.id)===String(id));}
function loanAccounts(){return (accountLoansView.data?.accounts || state.localAccounts || []).filter(row=>String(row.type || "").toUpperCase()!=="ESOP");}
function loanStatus(value){return t(({active:"Active loan",closed:"Paid off",paid:"Paid off",archived:"Archived loan"})[value] || "Unknown");}
function loanFrequency(value){return t(({none:"No automatic payments",weekly:"Weekly",monthly:"Monthly",quarterly:"Quarterly",yearly:"Yearly"})[value] || "Unknown");}
function loanAnnualRate(value){return Number.isFinite(value)?`${fmt(value*100,4)}%`:t("Unknown");}
function loanRecordedAt(value){const date=value?new Date(value):null;return date&&Number.isFinite(date.getTime())?new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jerusalem",day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"}).format(date):t("Unknown");}
function loanFailure(error,fallback){
  const specific={loan_amount_exceeds_precision:"This amount is too large to record precisely in the account currency.",loan_unsupported_currency_precision:"Loans cannot be recorded in this account currency. Choose another account.",loan_invalid_rate:"Enter a valid nonnegative annual interest rate. Zero is allowed.",loan_correction_must_be_today:"Balance corrections must use today's date in Israel.",loan_correction_reason_required:"Explain why the loan balance needs correction.",loan_payment_before_posted_history:"Choose a payment date on or after the last recorded payment.",loan_past_terms_change:"Choose today or a future date for new loan terms.",loan_terms_out_of_order:"Choose an effective date on or after the latest saved terms change.",loan_future_opening:"The loan balance or deposit date cannot be in the future.",loan_payment_before_effective_date:"The first payment must be on or after these terms take effect.",loan_name_required:"Enter a name for this loan.",loan_unpaid_cannot_archive:"Pay off the loan before archiving it.",loan_request_conflict:"This request may already have been recorded. Reload and review the loan history before creating another request."}[error?.code];
  if(specific)return specific;
  if(error?.status===401)return "Sign in again to manage loans.";
  if(error?.status===403)return "Your current permissions do not allow this loan change.";
  if(error?.status===409)return "This loan changed elsewhere. Your draft is retained. Reload the loan before trying again.";
  if(error?.status===404)return "This loan or account is no longer available. Reload the list.";
  if(error?.status===422)return "Check the loan dates, amounts and rate. Changes must follow the recorded loan history.";
  return fallback;
}
function loanInput(name,label,value="",type="text",extra=""){
  const date=type==="date",numeric=type==="number";
  const monetary=numeric && ["opening_principal","opening_interest","payment_amount","amount","principal","accrued_interest","cash_change"].includes(name);
  const v=accountLoansView,account=loanAccount(v.mode==="new"?v.draft?.account_id:v.detail?.account_id || v.account);
  const currency=account?.currency || v.detail?.currency || "USD",digits=loanCurrencyDigits(currency);
  const step=monetary?(digits===0?"1":`0.${"0".repeat(digits-1)}1`):"any";
  if(monetary)extra=extra.replace('min="0.01"',`min="${step}"`);
  return `<label class="field"><span>${loanText(label)}</span><input name="${esc(name)}" type="${date?"text":type}"${date?' class="date-field" inputmode="numeric" placeholder="dd/mm/yyyy" dir="ltr"':numeric?` inputmode="decimal" step="${step}" dir="ltr"`: ' dir="auto"'} value="${esc(date?formatDate(value):value ?? "")}" ${extra}/></label>`;
}
function loanSelect(name,label,value,options,extra=""){
  return `<label class="field"><span>${loanText(label)}</span><select name="${esc(name)}" ${extra}>${options.map(([key,text])=>`<option value="${esc(key)}"${String(key)===String(value)?" selected":""}>${loanText(text)}</option>`).join("")}</select></label>`;
}
function loanRequestId(){return globalThis.crypto?.randomUUID?.() || "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g,key=>{const value=Math.floor(Math.random()*16);return (key==="x"?value:(value&3)|8).toString(16);});}
function loanDraftFrom(row=null){
  const today=loanToday();
  if(!row)return {request_id:loanRequestId(),account_id:accountLoansView.account || String(loanAccounts()[0]?.id || ""),name:"",lender:"",opening_mode:"existing",opening_principal:"",opening_interest:"0",start_date:today,annual_rate:"",payment_frequency:"none",payment_amount:"",first_payment_date:"",notes:""};
  return {expected_revision:row.revision,name:row.name || "",lender:row.lender || "",annual_rate:Number.isFinite(row.current_rate ?? row.annual_rate)?String((row.current_rate ?? row.annual_rate)*100):"",effective_date:today,payment_frequency:row.payment_frequency || "none",payment_amount:row.payment_amount ?? "",first_payment_date:row.next_payment_date || row.first_payment_date || "",notes:row.notes || ""};
}
function captureAccountLoanDraft(){
  const v=accountLoansView,form=$("accountLoanForm") || $("accountLoanPaymentForm") || $("accountLoanCorrectionForm");
  if(!v.draft || !form)return;
  for(const field of form.querySelectorAll("[name]"))v.draft[field.name]=field.value;
}
function loanScheduleFields(draft){
  const scheduled=draft.payment_frequency!=="none",disabled=scheduled?"":"disabled";
  return `${loanSelect("payment_frequency","Automatic repayment frequency",draft.payment_frequency,[["none","No automatic payments"],["weekly","Weekly"],["monthly","Monthly"],["quarterly","Quarterly"],["yearly","Yearly"]])}<div class="loan-schedule-fields"${scheduled?"":" hidden"}>${loanInput("payment_amount","Total payment each time",draft.payment_amount,"number",`min="0.01" ${scheduled?"required":""} ${disabled}`)}${loanInput("first_payment_date","First payment date",draft.first_payment_date,"date",`${scheduled?"required":""} ${disabled}`)}</div>`;
}
function accountLoanForm(){
  const v=accountLoansView,d=v.draft,editing=v.mode==="edit",account=loanAccount(editing?v.detail?.account_id:d.account_id),currency=account?.currency || v.detail?.currency || "";
  const accountOptions=loanAccounts().map(row=>`<option value="${esc(row.id)}"${String(row.id)===String(d.account_id)?" selected":""}>${esc(accountLabel(row))}</option>`).join("");
  const disabled=v.busy?"disabled":"";
  return `<form id="accountLoanForm" class="loan-editor"><h3 tabindex="-1" id="accountLoanFormTitle">${loanText(editing?"Change loan terms":"Add loan")}</h3><fieldset ${disabled}><div class="loan-form-grid">${editing?"":`<label class="field loan-field-wide"><span>${loanText("Account")}</span><select name="account_id" required><option value="">${loanText("Choose account")}</option>${accountOptions}</select></label>`}${loanInput("name","Loan name",d.name,"text",'required maxlength="160"')}${loanInput("lender","Lender (optional)",d.lender,"text",'maxlength="160"')}${editing?loanInput("effective_date","Changes take effect on",d.effective_date,"date","required"):`${loanSelect("opening_mode","How to record this loan",d.opening_mode,[["existing","Existing loan — cash already recorded"],["new","New loan — deposit proceeds into this account"]])}${loanInput("opening_principal",d.opening_mode==="new"?"Loan amount":"Principal still owed",d.opening_principal,"number",'min="0.01" required')}${d.opening_mode==="existing"?loanInput("opening_interest","Unpaid interest at the balance date",d.opening_interest,"number",'min="0" required'):""}${loanInput("start_date",d.opening_mode==="new"?"Loan deposit date":"Balance date",d.start_date,"date","required")}`}${loanInput("annual_rate","Annual interest rate (%)",d.annual_rate,"number",'min="0" required')}${loanScheduleFields(d)}<label class="field loan-field-wide"><span>${loanText("Notes (optional)")}</span><textarea name="notes" maxlength="2000" dir="auto">${esc(d.notes || "")}</textarea></label></div><p class="section-note">${loanText("Amounts use the selected account's currency.")} <bdi>${esc(currency?currencyDisplayLabel(currency):t("Choose account"))}</bdi></p>${editing?`<p class="section-note">${loanText("Changes apply from their effective date. Earlier payments and terms remain in history.")}</p>`:`<p class="section-note">${loanText(d.opening_mode==="new"?"A new loan deposits its principal into account cash once. The loan remains a separate liability.":"An existing loan records the debt without adding cash. Do not enter the same borrowing again if it is already included in negative account cash.")}</p>`}<p class="section-note">${loanText("Interest accrues daily on principal using the annual rate and a 365-day year. Unpaid interest does not earn interest.")}</p>${d.payment_frequency!=="none"?`<p class="section-note">${loanText("Each payment includes interest first, then principal. Due payments are recorded locally on their dates, including missed dates when the app resumes. Cash can become negative. The app does not transfer money at your bank.")}</p>`:""}<div class="loan-actions"><button id="accountLoanSave" type="submit">${loanText(editing?"Save loan changes":"Save loan")}</button><button type="button" class="secondary" data-loan-cancel>${loanText("Cancel")}</button></div></fieldset></form>`;
}
function accountLoanPaymentForm(){
  const v=accountLoansView,d=v.draft,row=v.detail;
  return `<form id="accountLoanPaymentForm" class="loan-editor"><h3 id="accountLoanFormTitle" tabindex="-1">${loanText("Record loan payment")}</h3><fieldset ${v.busy?"disabled":""}><div class="loan-form-grid">${loanInput("payment_date","Payment date",d.payment_date,"date","required")}${loanInput("amount","Total payment amount",d.amount,"number",'min="0.01" required')}<label class="field loan-field-wide"><span>${loanText("Notes (optional)")}</span><input name="notes" maxlength="2000" dir="auto" value="${esc(d.notes)}"/></label></div><p class="section-note">${loanText("This reduces account cash. Interest is paid first; only the remainder reduces principal. The final payment is capped at the amount owed.")} <bdi>${esc(currencyDisplayLabel(row.currency))}</bdi></p>${row.payment_frequency!=="none"?`<p class="section-note">${loanText("Scheduled payments are already recorded automatically. Record a manual payment only for an additional repayment.")}</p>`:""}<div class="loan-actions"><button id="accountLoanSave" type="submit">${loanText("Record payment")}</button><button type="button" class="secondary" data-loan-cancel>${loanText("Cancel")}</button></div></fieldset></form>`;
}
function accountLoanCorrectionForm(){
  const v=accountLoansView,d=v.draft,row=v.detail;
  return `<form id="accountLoanCorrectionForm" class="loan-editor"><h3 id="accountLoanFormTitle" tabindex="-1">${loanText("Correct loan balance")}</h3><fieldset ${v.busy?"disabled":""}><p class="section-note">${loanText("Correction date")}: <bdi>${esc(formatDate(d.correction_date))}</bdi></p><div class="loan-form-grid">${loanInput("principal","Correct remaining principal",d.principal,"number",'min="0" required')}${loanInput("accrued_interest","Correct unpaid interest",d.accrued_interest,"number",'min="0" required')}${loanInput("cash_change","Separate cash correction (optional)",d.cash_change,"number")}<label class="field loan-field-wide"><span>${loanText("Reason for correction")}</span><textarea name="notes" maxlength="2000" required dir="auto">${esc(d.notes)}</textarea></label></div><p class="section-note">${loanText("Correct today's loan balance without changing earlier entries. Cash stays unchanged unless you explicitly enter a separate cash correction. Positive cash corrections add cash; negative corrections reduce it.")} <bdi>${esc(currencyDisplayLabel(row.currency))}</bdi></p><div class="loan-actions"><button id="accountLoanSave" type="submit">${loanText("Save balance correction")}</button><button type="button" class="secondary" data-loan-cancel>${loanText("Cancel")}</button></div></fieldset></form>`;
}
function loanHistoryType(value){return t(({opening:"Loan opening",created:"Loan opening",disbursement:"Loan deposit",payment:"Payment",scheduled_payment:"Scheduled payment",manual_payment:"Manual payment",terms:"Terms changed",terms_changed:"Terms changed",rate_change:"Interest rate changed",archived:"Archived loan",archive:"Archived loan",balance_corrected:"Balance corrected",accrual:"Interest accrued"})[value] || "Loan update");}
function loanHistoryHtml(row){
  const v=accountLoansView,history=Array.isArray(row.history)?row.history:[],size=25,pages=Math.max(1,Math.ceil(history.length/size));
  v.historyPage=Math.min(v.historyPage,pages-1);
  const ordered=[...history].reverse(),rows=ordered.slice(v.historyPage*size,(v.historyPage+1)*size);
  const amount=value=>Number.isFinite(value)?`<bdi>${esc(loanMoney(value,row.currency))}</bdi>`:"—";
  return `<section class="loan-history"><h3 id="accountLoanHistoryTitle" tabindex="-1">${loanText("Loan history")}</h3><p class="section-note">${loanText("Payment dates show when cash changed. Recorded at shows when the app saved the entry. Earlier entries are retained.")}</p>${rows.length?`<div class="loan-table-scroll" tabindex="0" role="region" aria-label="${loanText("Scrollable loan history")}"><table><thead><tr>${["Date","Loan event","Cash movement","Interest paid","Principal paid","Remaining principal","Unpaid interest","Recorded at","Recorded by"].map(label=>`<th scope="col">${loanText(label)}</th>`).join("")}</tr></thead><tbody>${rows.map(event=>`<tr><td><bdi>${esc(formatDate(event.date || event.event_date || event.effective_date || event.payment_date || ""))}</bdi></td><td>${esc(loanHistoryType(event.kind==="payment" && event.scheduled?"scheduled_payment":event.kind || event.type || event.event_type))}${event.terms?`<small>${loanText("Annual interest rate (%)")}: <bdi>${esc(loanAnnualRate(Number(event.terms.annual_rate)))}</bdi> · ${esc(loanFrequency(event.terms.payment_frequency))}${event.terms.payment_amount!==null && event.terms.payment_amount!==undefined?` · <bdi>${esc(loanMoney(Number(event.terms.payment_amount),row.currency))}</bdi>`:""}${event.terms.first_payment_date?` · <bdi>${esc(formatDate(event.terms.first_payment_date))}</bdi>`:""}</small>`:""}${event.kind==="balance_corrected"?`<small>${loanText("Previous principal")}: <bdi>${esc(loanMoney(event.principal_before,row.currency))}</bdi> · ${loanText("Previous unpaid interest")}: <bdi>${esc(loanMoney(event.accrued_interest_before,row.currency))}</bdi></small>`:""}${event.notes?`<small dir="auto">${esc(event.notes)}</small>`:""}</td><td>${amount(event.cash_change)}</td><td>${amount(event.kind==="payment"?event.interest:null)}</td><td>${amount(event.kind==="payment"?event.principal:null)}</td><td>${amount(event.principal_after ?? (event.kind==="opening"?event.principal:null))}</td><td>${amount(event.accrued_interest_after ?? (event.kind==="opening"?event.interest:null))}</td><td><bdi>${esc(loanRecordedAt(event.created_at))}</bdi></td><td dir="auto">${esc(event.actor?.kind==="system"?t("Scheduled processing"):event.actor?.username || t("Unknown"))}</td></tr>`).join("")}</tbody></table></div>${pages>1?`<div class="loan-history-pages"><button class="secondary compact-button" type="button" data-loan-history-page="${v.historyPage-1}"${v.historyPage===0?" disabled":""}>${loanText("Previous")}</button><span>${esc(t("History page {page} of {pages}").replace("{page}",String(v.historyPage+1)).replace("{pages}",String(pages)))}</span><button class="secondary compact-button" type="button" data-loan-history-page="${v.historyPage+1}"${v.historyPage===pages-1?" disabled":""}>${loanText("Next")}</button></div>`:""}`:`<p class="section-note">${loanText("No loan history is available.")}</p>`}</section>`;
}
function loanWarnings(row){
  const messages={loan_payment_below_interest:"The next payment is below the interest due. Unpaid interest remains and principal will not decrease.",loan_unpaid_interest:"Accrued interest has not yet been paid.",loan_negative_account_cash:"Account cash is negative after recorded activity.",loan_account_cash_unknown:"Account cash cannot be verified because its cash entries use different currencies.",loan_payments_pending:"Scheduled payments are awaiting local processing."};
  return (row.warnings || []).length?`<div class="loan-notes">${(row.warnings || []).map(code=>`<p class="section-note">${loanText(messages[code] || "Some loan details need review.")}</p>`).join("")}</div>`:"";
}
function accountLoanDetail(){
  const v=accountLoansView,row=v.detail;
  if(v.detailLoading)return `<p role="status">${loanText("Loading loan history…")}</p>`;
  if(!row)return "";
  const fact=(label,value)=>`<div><dt>${loanText(label)}</dt><dd><bdi>${esc(value)}</bdi></dd></div>`;
  const paid=["paid","closed"].includes(row.status),archived=row.status==="archived";
  return `<section class="loan-detail"><div class="section-head"><div><h3 tabindex="-1" id="accountLoanDetailTitle" dir="auto">${esc(row.name)}</h3><p class="section-note">${esc(accountLabel(loanAccount(row.account_id) || {}))}${row.lender?` · <span dir="auto">${esc(row.lender)}</span>`:""} · ${esc(loanStatus(row.status))}</p></div>${loanCanWrite()&&!archived?`<div class="loan-actions">${`<button type="button" class="secondary compact-button" data-loan-correct>${loanText("Correct loan balance")}</button>`}${!paid?`<button type="button" class="secondary compact-button" data-loan-payment>${loanText("Record payment")}</button><button type="button" class="secondary compact-button" data-loan-edit>${loanText("Change loan terms")}</button>`:`<button type="button" class="secondary compact-button" data-loan-archive>${loanText("Archive paid loan")}</button>`}</div>`:""}</div><dl class="loan-facts">${fact("Remaining principal",loanMoney(row.principal,row.currency))}${fact("Unpaid interest",loanMoney(row.accrued_interest,row.currency))}${fact("Total loan balance",loanMoney(row.total_due,row.currency))}${fact("Annual interest rate (%)",loanAnnualRate(row.current_rate ?? row.annual_rate))}${fact("Next payment date",row.next_payment_date?formatDate(row.next_payment_date):t("No payment scheduled"))}${fact("Next payment amount",Number.isFinite(row.next_payment_amount)?loanMoney(row.next_payment_amount,row.currency):t("Not applicable"))}</dl>${row.notes?`<p class="section-note" dir="auto">${esc(row.notes)}</p>`:""}${loanWarnings(row)}${v.mode==="edit"?accountLoanForm():v.mode==="payment"?accountLoanPaymentForm():v.mode==="correction"?accountLoanCorrectionForm():""}${loanHistoryHtml(row)}</section>`;
}
function renderAccountLoans(){
  const v=accountLoansView,target=$("accountLoansContent");if(!target)return;
  const active=document.activeElement,activeName=active?.closest?.("#accountLoansContent")?active.name || active.id:"",start=active?.selectionStart,end=active?.selectionEnd;
  const rows=(v.data?.items || []).filter(row=>!v.account || String(row.account_id)===v.account),disabled=v.busy?" disabled":"";
  let html=`<div class="loan-toolbar"><label class="field"><span>${loanText("Account")}</span><select id="accountLoansAccount"${disabled}><option value="">${loanText("All local accounts")}</option>${loanAccounts().map(row=>`<option value="${esc(row.id)}"${String(row.id)===v.account?" selected":""}>${esc(accountLabel(row))}</option>`).join("")}</select></label><div class="loan-actions">${loanCanWrite()?`<button type="button" id="accountLoanAdd"${disabled}>${loanText("Add loan")}</button>`:""}<button type="button" class="secondary" id="accountLoansReload"${disabled}>${loanText("Reload")}</button></div></div><p class="section-note">${loanText("Loans are separate account liabilities. Amounts are shown in each account's currency. Scheduled entries update local records; they do not send bank payments.")}</p>`;
  if(v.loading)html+=`<p class="status-line" role="status">${loanText("Loading loans…")}</p>`;
  if(v.error)html+=`<p class="status-line error" role="alert">${loanText(v.error)}</p>`;
  if(v.data){
    html+=rows.length?`<div class="loan-table-scroll" tabindex="0" role="region" aria-label="${loanText("Scrollable loan list")}"><table class="loan-list"><thead><tr>${["Loan","Total loan balance","Account","Annual interest rate (%)","Next payment date"].map(label=>`<th scope="col">${loanText(label)}</th>`).join("")}</tr></thead><tbody>${rows.map(row=>`<tr${row.id===v.selected?' class="loan-selected"':""}><td><button type="button" class="secondary compact-button loan-name-button" data-loan-select="${esc(row.id)}" aria-label="${esc(t("Details and history for {loan}").replace("{loan}",row.name))}"${disabled}><b dir="auto">${esc(row.name)}</b><small>${loanText("Details and history")}</small></button><small>${esc(loanStatus(row.status))}</small></td><td><bdi>${esc(loanMoney(row.total_due,row.currency))}</bdi></td><td>${esc(accountLabel(loanAccount(row.account_id) || {}))}</td><td><bdi>${esc(loanAnnualRate(row.current_rate ?? row.annual_rate))}</bdi></td><td><bdi>${esc(row.next_payment_date?formatDate(row.next_payment_date):t("No payment scheduled"))}</bdi></td></tr>`).join("")}</tbody></table></div>`:`<p class="loan-empty">${loanText(v.account?"No loans recorded for this account.":"No loans recorded.")}</p>`;
  }
  if(v.mode==="new")html+=accountLoanForm();else html+=accountLoanDetail();
  if(!loanCanWrite())html+=`<p class="section-note">${loanText("Viewer access: you can read loans and history. An operator or administrator can add loans, change terms and record payments.")}</p>`;
  html+=`<p id="accountLoansStatus" class="status-line" role="status" aria-live="polite">${loanText(v.busy?"Saving…":v.message)}</p>`;
  target.innerHTML=html;
  if(activeName){const node=[...target.querySelectorAll("[name],[id]")].find(node=>node.name===activeName || node.id===activeName);if(node){node.focus({preventScroll:true});if(Number.isInteger(start)&&Number.isInteger(end)&&["text","search","tel","url","password"].includes(node.type))node.setSelectionRange(start,end);}}
}
async function loadAccountLoans(){
  captureAccountLoanDraft();const v=accountLoansView,version=++v.version;v.loading=true;v.error="";renderAccountLoans();
  try{
    const data=await api("/api/local/loans");if(v!==accountLoansView || version!==v.version)return false;
    v.data=data;v.loading=false;
    if(v.account&&!loanAccounts().some(row=>String(row.id)===v.account))v.account="";
    if(v.selected&&!data.items?.some(row=>row.id===v.selected)){v.selected="";v.detail=null;v.mode="";}
    renderAccountLoans();return true;
  }catch(error){if(v!==accountLoansView || version!==v.version)return false;v.loading=false;v.error=loanFailure(error,"Could not load loans. Your draft is retained. Use Reload to retry.");renderAccountLoans();return false;}
}
async function selectAccountLoan(id,internal=false){
  const v=accountLoansView;if(v.busy&&!internal)return;captureAccountLoanDraft();const version=++v.version;
  v.selected=id;v.detail=null;v.mode="";v.draft=null;v.detailLoading=true;v.historyPage=0;v.message="";renderAccountLoans();
  try{const data=await api(`/api/local/loans/${encodeURIComponent(id)}`);if(v!==accountLoansView || version!==v.version)return;v.detail=data.loan || data.item || data;v.detailLoading=false;renderAccountLoans();loanReveal("accountLoanDetailTitle");}
  catch(error){if(v!==accountLoansView || version!==v.version)return;v.detailLoading=false;v.error=loanFailure(error,"Could not load this loan. Use Reload to retry.");renderAccountLoans();}
}
function openAccountLoans(accountId="",opener=document.activeElement){
  const owner=String(currentUser()?.id || "");
  if(accountLoansView.owner!==owner)accountLoansView=emptyAccountLoansView(owner);
  const v=accountLoansView;if(v.busy)return;
  captureAccountLoanDraft();if(accountId!==undefined && accountId!==null && v.account!==String(accountId)){v.account=String(accountId);v.selected="";v.detail=null;v.mode="";v.draft=null;v.version++;}
  openModal("accountLoansModal",opener);renderAccountLoans();loadAccountLoans();requestAnimationFrame(()=>{if(!$("accountLoansModal").hidden)$("accountLoansTitle")?.focus({preventScroll:true});});
}
function accountLoanStart(mode){
  const v=accountLoansView;if(v.busy||!loanCanWrite())return;
  captureAccountLoanDraft();v.mode=mode;v.message="";v.error="";
  v.draft=mode==="new"?loanDraftFrom():mode==="edit"?loanDraftFrom(v.detail):mode==="correction"?{request_id:loanRequestId(),expected_revision:v.detail.revision,correction_date:loanToday(),principal:v.detail.principal,accrued_interest:v.detail.accrued_interest,cash_change:"0",notes:""}:{request_id:loanRequestId(),expected_revision:v.detail.revision,payment_date:loanToday(),amount:v.detail.next_payment_amount ?? "",notes:""};
  renderAccountLoans();loanReveal("accountLoanFormTitle");
}
function accountLoanPayload(){
  const v=accountLoansView,d=v.draft,dateFields=v.mode==="new"?["start_date"]:v.mode==="edit"?["effective_date"]:v.mode==="correction"?["correction_date"]:["payment_date"];
  const number=(name,required=true)=>{if(!required && d[name]==="")return null;const value=Number(d[name]);if(d[name]==="" || !Number.isFinite(value))throw new Error("Enter valid loan amounts and an annual interest rate.");return value;};
  const date=name=>{const value=parseDateInput(d[name]);if(!value)throw new Error("Enter loan dates as dd/mm/yyyy.");return value;};
  for(const name of dateFields)date(name);
  if(v.mode==="correction")return {request_id:d.request_id,expected_revision:d.expected_revision,correction_date:date("correction_date"),principal:number("principal"),accrued_interest:number("accrued_interest"),cash_change:number("cash_change",false) ?? 0,notes:d.notes.trim()};
  if(v.mode==="payment")return {request_id:d.request_id,expected_revision:d.expected_revision,payment_date:date("payment_date"),amount:number("amount"),notes:d.notes.trim()};
  const scheduled=d.payment_frequency!=="none";
  const payload={name:d.name.trim(),lender:d.lender.trim(),annual_rate:number("annual_rate")/100,payment_frequency:d.payment_frequency,payment_amount:scheduled?number("payment_amount"):null,first_payment_date:scheduled?date("first_payment_date"):null,notes:d.notes.trim()};
  if(v.mode==="new")Object.assign(payload,{request_id:d.request_id,account_id:d.account_id,opening_mode:d.opening_mode,opening_principal:number("opening_principal"),opening_interest:d.opening_mode==="existing"?number("opening_interest"):0,start_date:date("start_date")});
  else Object.assign(payload,{expected_revision:d.expected_revision,effective_date:date("effective_date")});
  return payload;
}
async function saveAccountLoan(){
  const v=accountLoansView;if(v.busy||!loanCanWrite())return;captureAccountLoanDraft();let payload;
  try{payload=accountLoanPayload();}catch(error){v.message=error.message;renderAccountLoans();return;}
  const id=v.selected,mode=v.mode,operation=++v.operation;v.busy=true;v.message="";v.error="";renderAccountLoans();
  try{
    const result=await api(mode==="new"?"/api/local/loans":`/api/local/loans/${encodeURIComponent(id)}${mode==="payment"?"/payments":mode==="correction"?"/balance-corrections":""}`,{method:mode==="edit"?"PUT":"POST",body:JSON.stringify(payload)});
    if(v!==accountLoansView||operation!==v.operation)return;
    const saved=result.loan || result.item || result;v.selected=saved.id || id;v.mode="";v.draft=null;v.detail=null;
    const loaded=await loadAccountLoans();if(v.selected)await selectAccountLoan(v.selected,true);
    if(v!==accountLoansView||operation!==v.operation)return;
    if(typeof accountLoansDidChange==="function")await Promise.resolve(accountLoansDidChange()).catch(()=>{v.error="Loan saved, but other account views could not refresh. Reload the dashboard.";});
    if(v!==accountLoansView||operation!==v.operation)return;
    v.message=loaded?"Loan saved. Account cash and loan balances have been updated.":"Loan saved, but the list could not reload. Use Reload to retry.";
  }catch(error){if(v!==accountLoansView||operation!==v.operation)return;v.message=loanFailure(error,"Could not save this loan change. Your draft is retained. Check the fields and retry.");}
  if(v!==accountLoansView||operation!==v.operation)return;v.busy=false;renderAccountLoans();$(v.mode?"accountLoanSave":"accountLoanDetailTitle")?.focus({preventScroll:true});
}
async function archiveAccountLoan(){
  const v=accountLoansView;if(v.busy||!loanCanWrite()||!v.detail)return;
  const id=v.selected,operation=++v.operation;v.busy=true;v.message="";renderAccountLoans();
  try{await api(`/api/local/loans/${encodeURIComponent(id)}/archive`,{method:"POST",body:JSON.stringify({expected_revision:v.detail.revision})});if(v!==accountLoansView||operation!==v.operation)return;await loadAccountLoans();await selectAccountLoan(id,true);if(v!==accountLoansView||operation!==v.operation)return;v.message="Loan archived. Its history is retained.";}
  catch(error){if(v!==accountLoansView||operation!==v.operation)return;v.message=loanFailure(error,"Could not archive this loan. Reload and retry.");}
  if(v!==accountLoansView||operation!==v.operation)return;v.busy=false;renderAccountLoans();
}
async function reloadAccountLoans(){
  const v=accountLoansView;if(v.busy)return;captureAccountLoanDraft();const draft=v.draft?{...v.draft}:null,mode=v.mode,id=v.selected;
  const loaded=await loadAccountLoans();if(v!==accountLoansView||!loaded)return;
  if(id)await selectAccountLoan(id);
  if(v!==accountLoansView)return;
  if(draft && (mode==="new" || v.detail?.id===id)){
    v.mode=mode;v.draft=draft;if(mode!=="new")v.draft.expected_revision=v.detail.revision;
    v.message="Latest loan loaded. Your draft is retained; review it against the saved loan before saving.";renderAccountLoans();
  }
}
document.addEventListener("click",event=>{
  const opener=event.target.closest?.("[data-account-loans]");if(opener){openAccountLoans(opener.dataset.accountLoans,opener);return;}
  const v=accountLoansView,selected=event.target.closest?.("[data-loan-select]");if(selected){selectAccountLoan(selected.dataset.loanSelect);return;}
  if(event.target.closest?.("#accountLoanAdd")){accountLoanStart("new");return;}
  if(event.target.closest?.("[data-loan-edit]")){accountLoanStart("edit");return;}
  if(event.target.closest?.("[data-loan-payment]")){accountLoanStart("payment");return;}
  if(event.target.closest?.("[data-loan-correct]")){accountLoanStart("correction");return;}
  if(event.target.closest?.("[data-loan-archive]")){archiveAccountLoan();return;}
  if(event.target.closest?.("[data-loan-cancel]")&&!v.busy){v.mode="";v.draft=null;v.message="";renderAccountLoans();loanReveal(v.detail?"accountLoanDetailTitle":"accountLoanAdd");return;}
  if(event.target.closest?.("#accountLoansReload")&&!v.busy){reloadAccountLoans();return;}
  const page=event.target.closest?.("[data-loan-history-page]");if(page){v.historyPage=Math.max(0,Number(page.dataset.loanHistoryPage));renderAccountLoans();loanReveal("accountLoanHistoryTitle");}
});
document.addEventListener("input",event=>{if(event.target.closest?.("#accountLoansContent"))captureAccountLoanDraft();});
document.addEventListener("change",event=>{
  const v=accountLoansView;if(v.busy)return;
  if(event.target.id==="accountLoansAccount"){captureAccountLoanDraft();v.account=event.target.value;v.version++;v.selected="";v.detail=null;v.mode="";v.draft=null;v.message="";renderAccountLoans();loanReveal(v.detail?"accountLoanDetailTitle":"accountLoanAdd");return;}
  if(event.target.closest?.("#accountLoanForm")&&["payment_frequency","opening_mode","account_id"].includes(event.target.name)){captureAccountLoanDraft();renderAccountLoans();}
});
document.addEventListener("submit",event=>{if(["accountLoanForm","accountLoanPaymentForm","accountLoanCorrectionForm"].includes(event.target.id)){event.preventDefault();saveAccountLoan();}});
