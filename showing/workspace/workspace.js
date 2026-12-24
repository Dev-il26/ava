(() => {
  'use strict';
  // Presentation examples only. No wire format, storage or transport.
  const me = 'Jules';
  const states = {
    review: ['Needs your review', 'Check the home and time. Your review alone cannot book a visit.'],
    reviewed: ['Reviewed · booking pending', 'Check the calendar, travel time and listing permission before anyone travels.'],
    blocked: ['Verification required', 'Hold the visit. Ask the team to verify availability, travel time and listing permission.'],
    callback: ['Callback requested', 'Follow up about parking. Only mark resolved once a person has handled it.'],
    clarify: ['Needs clarification', 'Have a person clarify whether a callback or a showing is wanted. Neither time was selected.'],
    referred: ['Needs clarification', 'Team lead to clarify the request. Neither time has been reserved.'],
    simulated: ['Simulation only', 'Do not send the buyer to the home. This result uses fictional checks only.'],
    resolved: ['Callback resolved', 'No further callback task. No showing created.'],
    closed: ['Review closed', 'No showing created.'],
    cancelled: ['Cancelled', 'Keep this request closed.']
  };
  const tue = 'Tue, Feb 3, 2032';
  const items = [
    {key:'correction', who:'Morgan Sample', kind:'Correction', owner:me, state:'review',
      before:['Unit 3', tue+' · 2:00 pm ET'], unit:'Unit 4', time:'Wed, Feb 4, 2032 · 10:30 am ET', revision:2},
    {key:'provider-block', who:'Jordan Example', kind:'Showing', owner:me, state:'reviewed',
      unit:'Unit 2', time:tue+' · noon ET', revision:1},
    {key:'callback-only', who:'Casey Sample', kind:'Callback', owner:null, state:'callback',
      subject:'Parking question only', reason:'Callback only. No visit requested.'},
    {key:'manual-review-conflict', who:'Riley Example', kind:'Human review', owner:null, state:'clarify',
      subject:'Unit 5 · conflicting requests', reason:'Callback or showing? Thursday at 11 am and 3 pm conflict. No appointment created.'},
    {key:'clean-fixture', who:'Avery Sample', kind:'Showing', owner:me, state:'review',
      unit:'Unit 1', time:tue+' · 10:00 am ET', revision:1}
  ];
  const done = item => ['closed','resolved','cancelled','simulated'].includes(item.state);
  const views = {
    Open: item => !done(item),
    Mine: item => !done(item) && item.owner === me,
    Done: done
  };
  const label = item => states[item.state][0];
  const next = item => states[item.state][1];
  const owner = item => item.owner || 'Unassigned';
  const topic = item => item.subject || item.unit+' · '+item.time;
  const context = item => {
    if (item.state === 'blocked') return 'Calendar and travel checks are missing. Listing permission is also missing.';
    if (item.state === 'simulated') return 'Fictional availability, travel and listing permission checks passed.';
    if (item.state === 'cancelled') return 'The simulated visit was cancelled. No real booking existed.';
    if (item.before) return 'The home and time changed. The earlier review no longer applies.';
    if (item.state === 'resolved') return 'Parking follow-up marked handled in this mock. No call was made.';
    if (item.state === 'closed') return 'Team lead review ended without selecting a time or creating a visit.';
    return item.reason || 'No visit is confirmed. Calendar, travel and listing permission still need verification.';
  };
  const actions = {
    review: [['Mark reviewed','reviewed']],
    reviewed: [['Check fictional evidence','blocked']],
    callback: [['Mark callback resolved','resolved']],
    clarify: [['Route to team lead','referred'],['Close without a showing','closed']],
    blocked: [['Assign verification to lead','blocked','Team lead']],
    simulated: [['Cancel simulated visit','cancelled']]
  };
  function options(item) {
    if (!item.owner) return [['Take ownership', item.state, me]];
    if (item.owner !== me) return [];
    if (item.state === 'reviewed' && item.key === 'clean-fixture')
      return [['Run fictional checks','simulated']];
    return actions[item.state] || [];
  }

  const $ = id => document.getElementById(id);
  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function button(text, run, cls) {
    const node = el('button',text,cls);
    node.addEventListener('click',run);
    return node;
  }
  function badge(item) {
    const warn = !done(item);
    return el('span',label(item),warn ? 'badge warn' : 'badge');
  }
  function field(name, value, old) {
    const row = el('div',null,old ? 'change' : '');
    const data = el('dd');
    if (old) data.append(el('del','Previously '+old));
    data.append(value);
    row.append(el('dt',name+(old ? ' · Changed' : '')),data);
    return row;
  }

  let selected = items[0], view = 'Open', generation = 0, draft = null;
  function clearPreview() {
    draft = null;
    $('draft').hidden = true;
    $('text').textContent = '';
    $('preview').setAttribute('aria-expanded','false');
    $('preview').textContent = 'Preview note';
    $('copy').disabled = true;
    $('notice').textContent = '';
  }
  function renderQueue() {
    const counts = Object.entries(views).map(([name,test]) => [name,items.filter(test).length]);
    $('totals').textContent = items.filter(i=>!done(i) && !i.owner).length+' unassigned · '+
      items.filter(i=>!done(i) && i.owner && i.owner!==me).length+' with team lead';
    $('filters').replaceChildren(...counts.map(([name,count])=>{
      const node = button(name+' '+count,()=>{
        view = name;
        if (!views[view](selected)) selected = items.find(views[view]);
        render();
        $('filters').querySelector('[aria-pressed=true]').focus();
      });
      node.disabled = count === 0;
      node.setAttribute('aria-pressed',String(view===name));
      return node;
    }));
    $('rows').replaceChildren(...items.filter(views[view]).map(item=>{
      const row = button('',()=>{
        selected = item;
        render();
        focusDetail();
      },'row');
      row.setAttribute('aria-current',String(item===selected));
      const line = el('span',null,'between');
      line.append(el('b',item.who),el('span',owner(item),'small'));
      row.append(line,el('span',topic(item)),badge(item));
      if (item.before) row.append(el('span','Home and time changed','small'));
      const li = el('li');
      li.append(row);
      return li;
    }));
  }
  function focusDetail() {
    $('detail').focus({preventScroll:true});
    $('detail').scrollIntoView({block:'start'});
  }
  function render(message='') {
    generation++;
    clearPreview();
    renderQueue();
    const item = selected;
    const head = el('div',null,'between');
    head.append(el('span',item.kind+(item.revision ? ' · Revision '+item.revision : ''),'kind'),badge(item));
    const assignee = el('div',null,'between owner');
    assignee.append(el('span','Owner · '+owner(item)));
    const fields = el('dl');
    if (item.unit) fields.append(field('Home',item.unit,item.before?.[0]),field('Requested time',item.time,item.before?.[1]));
    else fields.append(field('Topic',item.subject));
    const panel = el('div',null,'next');
    const buttons = el('div',null,'actions');
    panel.append(el('h3',done(item) ? 'Outcome' : 'Next step'),el('p',next(item)),buttons);
    const version = generation;
    for (const [title,state,assign] of options(item)) {
      buttons.append(button(title,()=>{
        if (version!==generation || selected!==item) return;
        const discarded = !!draft;
        item.state = state;
        if (assign) item.owner = assign;
        if (state==='referred') item.owner = 'Team lead';
        if (!views[view](item)) view = done(item) ? 'Done' : 'Open';
        render('Mock updated. '+label(item)+'. Owner · '+owner(item)+'.'+
          (discarded ? ' Previous note cleared. Preview again.' : ''));
        focusDetail();
      },'primary'));
    }
    const name = el('h2',item.who);
    name.id = 'who';
    $('body').replaceChildren(head,name,el('p','Simulation only · Customer confirmed=false'),
      assignee,fields,el('p',context(item),'reason'),panel);
    $('notice').textContent = message;
  }
  $('back').addEventListener('click',()=>{
    $('rows').querySelector('[aria-current=true]').focus({preventScroll:true});
    $('filters').scrollIntoView({block:'start'});
  });

  // Positive allowlist only. No internal IDs, history, contacts or previous time in the note.
  function note(item) {
    return [
      'SIMULATION ONLY | Fictional data | Customer confirmed=false',
      item.kind+' | '+item.who,
      topic(item)+(item.revision ? ' | Revision '+item.revision : ''),
      'Status: '+label(item)+' | Owner: '+owner(item),
      context(item),
      (done(item) ? 'Outcome: ' : 'Next: ')+next(item)
    ].join('\n');
  }
  $('preview').addEventListener('click',()=>{
    if (draft) {
      clearPreview();
      return;
    }
    draft = {generation, key:selected.key, text:note(selected)};
    $('text').textContent = draft.text;
    $('preview').textContent = 'Hide preview';
    $('preview').setAttribute('aria-expanded','true');
    $('draft').hidden = false;
    $('copy').disabled = false;
    $('notice').textContent = '';
    $('draft').scrollIntoView({block:'nearest'});
  });
  $('copy').addEventListener('click',async event=>{
    if (!event.isTrusted || !draft || $('copy').disabled) return;
    const snapshot = draft;
    // Local changes only. A future connected version must independently reread Core.
    if (snapshot.generation!==generation || snapshot.key!==selected.key ||
        snapshot.text!==note(selected) || snapshot.text!==$('text').textContent) {
      render('Note changed. Preview again.');
      $('preview').focus();
      return;
    }
    $('copy').disabled = true;
    try {
      await navigator.clipboard.writeText(snapshot.text);
      if (snapshot===draft) $('notice').textContent = 'Fictional note copied. Nothing sent to a CRM.';
    } catch {
      if (snapshot===draft) $('notice').textContent = 'Clipboard unavailable. Select the preview and copy manually.';
    } finally {
      if (snapshot===draft) $('copy').disabled = false;
    }
  });
  render();
})();
