(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const layout=document.querySelector('.layout');
  const summary=document.querySelector('.summary');
  const time=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',dateStyle:'medium',timeStyle:'short'});
  const when=value=>time.format(new Date(value))+' ET';
  const cap=str=>str ? str[0].toUpperCase()+str.slice(1).replaceAll('_',' ') : 'Unassigned';
  const kinds={viewing:'Showing',callback:'Callback',manual_review:'Human review'};
  const outcomes={handled:'Handled',referred:'Referred',duplicate:'Duplicate',source_closed:'Source closed'};
  const holdLabel='Conflicting information · review required';
  const pending=r=>r.status!=='resolved';
  const label=r=>{
    if(r.integrity.held)return holdLabel;
    if(r.source_status==='confirmed')return 'Simulation only';
    if(r.resolution==='source_closed')return r.source_status==='cancelled'?'Cancelled':'Source closed';
    if(!pending(r))return r.kind==='callback'?'Callback resolved':'Review resolved';
    if(r.kind==='callback')return 'Callback requested';
    if(r.kind==='manual_review')return 'Needs clarification';
    return r.source_status==='approved'?'Reviewed · booking pending':'Needs your review';
  };
  function instruction(r) {
    if(!pending(r))return 'Review closed. No further action here.';
    if(r.kind==='callback')return 'Handle the follow-up separately before resolving. No call is placed here.';
    if(r.kind==='manual_review')return 'Have a person clarify the request. Do not select a disputed value.';
    return 'Verification required. Check the current request with the team before anyone travels.';
  }
  function title(r) {
    if(r.kind==='manual_review')return 'Human review';
    if(r.kind==='callback')return 'Callback request';
    return r.listing_ref || 'Showing request';
  }
  function el(tag,text,cls) {
    const n=document.createElement(tag);
    if(text!==undefined)n.textContent=text;
    if(cls)n.className=cls;
    return n;
  }
  function button(text,fn,cls) {
    const b=el('button',text,cls);
    b.addEventListener('click',fn);
    return b;
  }
  const badge=r=>el('span',label(r),pending(r)?'badge warn':'badge');
  let activeRow,visible;
  const requireCurrent=ok=>{if(!ok)throw new Error('409');};
  let queue,detail,draft,busy=false,view='Open';
  const filters={
    Open:pending,
    Mine:r=>pending(r)&&r.assignee===queue.reviewer,
    Done:r=>!pending(r)
  };
  async function api(data) {
    const opt={headers:{'X-Workspace':'review-v1'},cache:'no-store',credentials:'omit',redirect:'error'};
    if(data) {
      opt.method='POST';
      opt.headers['Content-Type']='application/json';
      opt.body=JSON.stringify(data);
    }
    const response=await fetch('/desk',opt);
    if(!response.ok)throw new Error(String(response.status));
    const value=await response.json();
    requireCurrent(value.confirmed===false);
    return value;
  }
  function clearDraft() {
    draft=null;
    $('draft').hidden=true;
    $('text').textContent='';
    $('preview').textContent='Preview note';
    $('preview').setAttribute('aria-expanded','false');
    $('notice').textContent='';
  }
  function clearAll() {
    clearDraft();
    summary.hidden=true;
    queue=detail=activeRow=visible=null;
    for(const id of ['body','rows','filters','totals'])$(id).replaceChildren();
    $('session').textContent='Checking session…';
  }
  function focusDetail() {
    $('detail').focus({preventScroll:true});
    $('detail').scrollIntoView({block:'start'});
  }
  async function run(task,focus) {
    if(busy)return;
    busy=true;
    layout.inert=true;
    layout.setAttribute('aria-busy','true');
    $('refresh').disabled=true;
    try {
      await task();
    } catch(error) {
      clearAll();
      $('session').textContent='Queue paused · Refresh to reread Core';
      $('notice').textContent=error.message==='409' ?
        'Review changed or action unavailable. Preview cleared. Refresh before deciding again.' :
        'Access or current state could not be verified. Refresh to check the result before retrying.';
      if(error.message==='409'){
        try {
          adopt(await api({op:'load'}));
          $('notice').textContent='Review changed or unavailable. Previous preview discarded. Check the current review.';
        } catch { clearAll(); $('notice').textContent='Unable to verify. Refresh before continuing.'; }
      }
      focus='detail';
    } finally {
      busy=false;
      $('refresh').disabled=false;
      layout.inert=false;
      layout.setAttribute('aria-busy','false');
      if(focus==='detail')focusDetail();
      if(focus==='filter')$('filters').querySelector('[aria-pressed=true]')?.focus();
      if(focus==='preview'){
        $('preview').focus({preventScroll:true});
        $('draft').scrollIntoView({block:'nearest'});
      }
      if(focus==='copy'){
        ($('draft').hidden ? $('preview') : $('copy')).focus({preventScroll:true});
        $('notice').scrollIntoView({block:'nearest'});
      }
    }
  }
  function renderQueue() {
    const {items,writable,reviewer}=queue;
    const m={assigned:items.filter(r=>r.status==='assigned').length,resolved:items.filter(r=>!pending(r)).length};
    for(const k of Object.keys(kinds))m[k]=items.filter(r=>pending(r)&&r.kind===k).length;
    $('session').textContent=cap(reviewer)+(writable?' · Reviewer':' · Read only')+' · Toronto time';
    $('totals').textContent='Outstanding   ·   '+m.viewing+' showings   ·   '+m.callback+' callbacks   ·   '+
      m.manual_review+' human reviews   ·   '+m.assigned+' assigned   ·   '+m.resolved+' resolved';
    $('filters').replaceChildren(...Object.entries(filters).map(([name,test])=>{
      const n=items.filter(test).length;
      const b=button(name+' '+n,()=>run(()=>choose(items.find(test),name),'filter'));
      b.setAttribute('aria-pressed',String(name===view));
      b.disabled=!n;
      return b;
    }));
    $('rows').replaceChildren(...items.filter(filters[view]).map(r=>{
      const li=el('li');
      const b=button('',()=>run(()=>choose(r),'detail'),'row');
      b.setAttribute('aria-current',String(r===detail?.item));
      const line=el('span',undefined,'between');
      line.append(el('b',title(r)),el('span',cap(r.assignee),'small'));
      b.append(line,el('span',r.starts_at?when(r.starts_at):'Received '+when(r.created_at)),badge(r));
      if(r.appointment_revision>1)b.append(el('span','Updated request · Check current details','small'));
      if(r===detail?.item)activeRow=b;
      li.append(b);
      return li;
    }));
  }
  function controls(r) {
    const panel=el('div',undefined,'next');
    panel.append(el('h3',pending(r)?'Next step':'Outcome'),el('p',instruction(r)));
    panel.append(el('p','Review decisions never approve, book, cancel or contact anyone.','guard'));
    if(!detail.writable) {
      panel.append(el('p','Read-only observer','readonly'));
      return panel;
    }
    const buttons=el('div',undefined,'actions');
    const who=detail.reviewer;
    function action(text,body,style) {
      buttons.append(button(text,()=>run(async()=>{
        clearDraft();
        verifySelection();
        const {action:op,...fields}=body;
        adopt(await api({op,turn:queue.turn,...fields}));
        $('notice').textContent='Review updated. Showing current Core details.';
      },'detail'),style));
    }
    if(pending(r)) {
      for(const assignee of [who,who==='alice'?'bob':'alice']) {
        if(assignee===r.assignee)continue;
        action(assignee===who?(r.assignee?'Take over':'Claim review'):'Assign to '+cap(assignee),
          {action:'assign',assignee},assignee===who?'primary':'');
      }
      if(r.assignee===who) {
        for(const resolution of ['handled','referred','duplicate'])
          action('Resolve · '+outcomes[resolution],{action:'resolve',resolution},resolution==='handled'?'primary':'');
      }
    } else if(r.resolution!=='source_closed')action('Reopen review',{action:'reopen'});
    panel.append(buttons);
    return panel;
  }
  function renderDetail() {
    const {item:r,audit,writable,needsRefresh}=detail;
    const head=el('div',undefined,'between');
    head.append(el('span',kinds[r.kind]+' · Review revision '+r.revision,'kind'),badge(r));
    const h=el('h2',title(r));
    h.id='who';
    const body=$('body');
    body.replaceChildren(head,h,el('p','Simulation only · Customer confirmed=false'),
      el('div','Owner · '+cap(r.assignee)+'   /   '+(outcomes[r.resolution] || cap(r.status)),'owner'));
    const dl=el('dl');
    function field(name,value,changed=false){
      const row=el('div',undefined,changed?'change':'');
      row.append(el('dt',name),el('dd',value));
      dl.append(row);
    }
    if(r.integrity.held) {
      const warning=el('div',undefined,'hold');
      warning.setAttribute('role','alert');
      warning.append(el('h3',holdLabel),el('p','Stop here. Review decisions and transfers are locked. Only a separate authorized adjudicator can examine this conflict.'));
      if(queue.canEscalate)warning.append(button('Escalate to adjudicator',()=>run(async()=>{
        verifySelection();
        adopt(await api({op:'escalate',turn:queue.turn}));
        $('notice').textContent='Flagged for the separate adjudicator. Refresh to check the current state.';
      },'detail')));
      else warning.append(el('p','Ask the trusted local supervisor to route this held review to the adjudicator. Do not send source details.'));
      body.append(warning);
    } else if(r.kind==='viewing') {
      field('Current request · Booking revision '+r.appointment_revision,r.starts_at ? when(r.starts_at) : 'Unavailable for this role',r.appointment_revision>1);
      if(needsRefresh)
        field('Conflict cleared','Transfer still locked. A separate authorized source refresh or correction is required. No approval was granted.',true);
      else if(r.appointment_revision>1)
        field('Source updated','Check the current home and time. Prior details require a separate history grant.',true);
      body.append(dl,el('p','Verification required · Provider proof, travel checks and approval details are unavailable to reviewers.','reason'));
    } else if(r.kind==='manual_review') {
      body.append(el('p','Clarify through the authorized review process. Disputed values are withheld here.','reason'));
    } else {
      body.append(el('p','Requested '+when(r.created_at)+' · Use the authorized callback workflow. No contact data is shown.','reason'));
    }
    const history=el('details'),entries=el('ul');
    for(const a of audit) {
      const li=el('li','Revision '+a.revision+' · '+cap(a.actor)+' · '+cap(a.action));
      li.append(el('span',when(a.occurred_at)));
      entries.append(li);
    }
    history.append(el('summary','Review history ('+audit.length+')'),entries);
    if(!r.integrity.held)body.append(controls(r));
    body.append(history);
    const canRequest=writable && pending(r) && !r.integrity.held && !needsRefresh && r.kind==='viewing' &&
      !!r.listing_ref && [null,queue.reviewer].includes(r.assignee) && ['pending_approval','approved'].includes(r.source_status);
    summary.hidden=!canRequest;
    if(!canRequest && !r.integrity.held)body.append(el('p','Transfer unavailable for this role or request.','guard'));
  }

  function adopt(result) {
    clearAll();
    requireCurrent(result.items.every(i=>i.confirmed===false && typeof i.integrity?.held==='boolean' &&
      Number.isInteger(i.integrity.generation) && i.integrity.generation>=0));
    queue=result;
    const item=queue.items[queue.position];
    if(item) {
      detail={...queue,item};
      if(!filters[view](item))view=pending(item)?'Open':'Done';
      renderDetail();
    } else $('body').append(el('h2','No reviews'));
    renderQueue();
    if(item)visible=selection();
  }
  function selection(){
    return [activeRow.innerText,$('session').innerText,$('who').innerText,$('body').querySelector('.kind').innerText,$('body').querySelector('.owner').innerText,$('body').querySelector('.badge').innerText,$('body').querySelector('dl')?.innerText,queue.position,queue.turn].join('|');
  }
  function verifySelection(){
    requireCurrent(queue && activeRow && document.querySelectorAll('.row[aria-current=true]').length===1 &&
      document.querySelector('.row[aria-current=true]')===activeRow && activeRow.checkVisibility() &&
      $('who').checkVisibility() && $('body').querySelector('.kind').checkVisibility() && selection()===visible);
  }
  async function choose(row,target=view) {
    const position=queue.items.indexOf(row),turn=queue.turn;
    clearAll();
    const result=await api({op:'select',turn,position});
    view=target;
    adopt(result);
  }
  async function refresh(){
    clearAll();
    adopt(await api({op:'load'}));
  }
  function sameDraft(d) {
    verifySelection();
    requireCurrent(d && draft===d && !$('draft').hidden && $('text').checkVisibility({visibilityProperty:true,opacityProperty:true}) &&
      $('text').innerText===d.text && $('text').textContent===d.text);
  }
  async function transfer(op){
    verifySelection();
    const r=detail.item;
    requireCurrent(queue.writable && !summary.hidden && !r.integrity.held && pending(r));
    const result=await api({op,turn:queue.turn});
    verifySelection();
    requireCurrent(result.turn===queue.turn && result.reviewer===queue.reviewer &&
      result.revision===r.revision && result.appointment_revision===r.appointment_revision);
    return result;
  }
  $('preview').onclick=e=>{
    if(!e.isTrusted)return;
    if(draft){clearDraft();return;}
    run(async()=>{
      draft=await transfer('preview');
      $('text').textContent=draft.text;
      $('preview').textContent='Hide preview';
      $('preview').setAttribute('aria-expanded','true');
      $('draft').hidden=false;
    },'preview');
  };
  $('copy').onclick=e=>{
    if(!e.isTrusted || !draft)return;
    run(async()=>{
      const snapshot=draft;
      sameDraft(snapshot);
      const checked=await transfer('copy_check');
      sameDraft(snapshot);
      requireCurrent(checked.text===snapshot.text);
      clearDraft();
      try {
        if(!navigator.userActivation?.isActive || !document.hasFocus())throw Error();
        await navigator.clipboard.writeText(checked.text);
        $('notice').textContent='Copied after a fresh check. No CRM write. Changes after the check remain possible.';
      } catch {
        $('notice').textContent='Clipboard unavailable or activation expired. Preview again. Nothing sent.';
      }
    },'copy');
  };
  $('back').onclick=()=>{
    const row=$('rows').querySelector('[aria-current=true]');
    (row || $('refresh')).focus({preventScroll:true});
    $('filters').scrollIntoView({block:'start'});
  };
  $('refresh').onclick=()=>run(refresh,'filter');
  window.addEventListener('pagehide',clearAll);
  window.addEventListener('pageshow',e=>{if(e.persisted)run(refresh);});
  run(refresh);
})();
