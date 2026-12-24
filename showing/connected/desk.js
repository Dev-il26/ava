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
  const reasons={
    mixed_intent:'Mixed requests',revision_conflict:'Conflicting changes',correction_after_attempt:'Late correction',
    post_confirmation_correction:'Change after a simulation',uncertain_identity:'Identity unclear',
    ambiguous_details:'Unclear details',delivery_uncertain:'Delivery uncertain',other:'Review needed'
  };
  const pending=r=>r.status!=='resolved';
  const label=r=>{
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
    if(r.kind==='manual_review')return reasons[r.reason] || 'Human review';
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
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const requireCurrent=ok=>{if(!ok)throw new Error('409');};
  let queue,detail,draft,busy=false,view='Open';
  const filters={
    Open:pending,
    Mine:r=>pending(r)&&r.assignee===queue.reviewer,
    Done:r=>!pending(r)
  };
  async function api(path,data) {
    const opt={headers:{'X-Workspace':'review-v1'},cache:'no-store',credentials:'omit',redirect:'error'};
    if(data) {
      opt.method='POST';
      opt.headers['Content-Type']='application/json';
      opt.body=JSON.stringify(data);
    }
    const response=await fetch(path,opt);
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
    queue=detail=null;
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
    const {items,writable,reviewer,metrics:m}=queue;
    $('session').textContent=cap(reviewer)+(writable?' · Reviewer':' · Read only')+' · Toronto time';
    $('totals').textContent='Outstanding   ·   '+m.viewing+' showings   ·   '+m.callback+' callbacks   ·   '+
      m.manual_review+' human reviews   ·   '+m.assigned+' assigned   ·   '+m.resolved+' resolved';
    $('filters').replaceChildren(...Object.entries(filters).map(([name,test])=>{
      const n=items.filter(test).length;
      const b=button(name+' '+n,()=>run(()=>load(null,name),'filter'));
      b.setAttribute('aria-pressed',String(name===view));
      b.disabled=!n;
      return b;
    }));
    $('rows').replaceChildren(...items.filter(filters[view]).map(r=>{
      const li=el('li');
      const b=button('',()=>run(()=>load(r.review_id,view),'detail'),'row');
      b.setAttribute('aria-current',String(r.review_id===detail?.item.review_id));
      const line=el('span',undefined,'between');
      line.append(el('b',title(r)),el('span',cap(r.assignee),'small'));
      b.append(line,el('span',r.starts_at?when(r.starts_at):'Received '+when(r.created_at)),badge(r));
      if(r.appointment_revision>1)b.append(el('span','Updated request · Check current details','small'));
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
        await api('/items/'+r.review_id+'/actions',{...body,expected_revision:r.revision});
        await load(r.review_id,view);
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
    const {item:r,disputes,audit,callbackNumber,writable}=detail;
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
    if(r.kind==='viewing') {
      field('Current request · Booking revision '+r.appointment_revision,when(r.starts_at),r.appointment_revision>1);
      if(r.appointment_revision>1 || audit.some(e=>e.action==='source_changed'))
        field('Source updated','Recheck current details. Earlier values are unavailable.',true);
      body.append(dl,el('p','Verification required · Provider proof, travel checks and approval details are unavailable to reviewers.','reason'));
    } else if(r.kind==='manual_review') {
      for(const d of disputes)field('Disputed · '+cap(d.field),
        'Original: '+(d.original??'Missing')+' / Proposed: '+(d.proposed??'Missing'),true);
      body.append(dl,el('p','Exception only. Neither version changes a source record here.','reason'));
    } else {
      body.append(el('p','Requested '+when(r.created_at)+' · No showing attached.','reason'));
      if(callbackNumber) {
        const box=el('details');
        box.append(el('summary','Fictional callback number'),el('p',callbackNumber));
        body.append(box);
      }
    }
    const history=el('details'),entries=el('ul');
    for(const a of audit) {
      const li=el('li','Revision '+a.revision+' · '+cap(a.actor)+' · '+cap(a.action));
      li.append(el('span',when(a.occurred_at)+' · '+cap(a.assignee)+(a.resolution?' · '+outcomes[a.resolution]:'')));
      entries.append(li);
    }
    history.append(el('summary','Review history ('+audit.length+')'),entries);
    body.append(controls(r),history);
    summary.hidden=!writable;
  }
  async function load(id,target) {
    clearAll();
    queue=await api('/queue');
    const {items,metrics:m}=queue;
    for(const k of Object.keys(kinds))requireCurrent(m[k]===items.filter(r=>pending(r)&&r.kind===k).length);
    requireCurrent(m.assigned===items.filter(r=>r.status==='assigned').length &&
      m.resolved===items.filter(r=>!pending(r)).length);
    let row=id && items.find(r=>r.review_id===id);
    if(id)requireCurrent(row);
    view=target;
    if(row && !filters[view](row))view=pending(row)?'Open':'Done';
    if(!items.some(filters[view]))view=items.some(pending)||!items.length?'Open':'Done';
    row=row || items.find(filters[view]);
    if(row) {
      detail=await api('/items/'+row.review_id);
      requireCurrent(same(row,detail.item) && detail.reviewer===queue.reviewer && detail.writable===queue.writable);
      renderDetail();
    } else {
      const h=el('h2','No requests');
      h.id='who';
      $('body').append(h);
    }
    renderQueue();
  }

  // Only fixed phrases, role enums, a formatted time and revision. No free-form source fields.
  function note(d) {
    const r=d.item;
    return ['SIMULATION ONLY | Fictional | Customer confirmed=false',
      (r.kind==='manual_review' ? title(r) : kinds[r.kind])+' | '+label(r)+' | Review revision '+r.revision,
      'Owner: '+cap(r.assignee)+' | '+(outcomes[r.resolution]||cap(r.status)),
      r.starts_at?'Requested: '+when(r.starts_at):'Received: '+when(r.created_at),
      instruction(r)].join('\n');
  }
  async function fresh() {
    const current=await api('/items/'+detail.item.review_id);
    requireCurrent(current.writable && same(detail,current));
    return current;
  }
  $('preview').onclick=()=>{
    if(draft){clearDraft();return;}
    run(async()=>{
      const current=await fresh();
      draft={detail:current,text:note(current)};
      $('text').textContent=draft.text;
      $('draft').hidden=false;
      $('preview').textContent='Hide preview';
      $('preview').setAttribute('aria-expanded','true');
    },'preview');
  };
  $('copy').onclick=e=>{
    if(!e.isTrusted || !draft)return;
    run(async()=>{
      const snapshot=draft;
      const current=await fresh();
      requireCurrent(snapshot===draft && same(current,snapshot.detail) &&
        note(current)===snapshot.text && $('text').textContent===snapshot.text);
      try {
        if(!navigator.userActivation?.isActive || !document.hasFocus())throw Error();
        await navigator.clipboard.writeText(snapshot.text);
        $('notice').textContent='Copied after a current reread. No CRM write. Changes after the read remain possible.';
      } catch {
        clearDraft();
        $('notice').textContent='Copy unavailable or activation expired. Check browser permissions and preview again.';
      }
    },'copy');
  };
  $('back').onclick=()=>{
    const row=$('rows').querySelector('[aria-current=true]');
    (row || $('refresh')).focus({preventScroll:true});
    $('filters').scrollIntoView({block:'start'});
  };
  $('refresh').onclick=()=>run(()=>load(detail?.item.review_id,view),'filter');
  window.addEventListener('pagehide',clearAll);
  window.addEventListener('pageshow',e=>{if(e.persisted)run(()=>load(null,'Open'));});
  run(()=>load(null,'Open'));
})();
