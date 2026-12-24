(() => {
  const $=id=>document.getElementById(id), E=AvaEngine;
  const esc=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  let desk=ShowingDesk.create(), last=null, busy=false, rendered=[];
  function mode(standalone) {
    $('mock').hidden=standalone; $('solo').hidden=!standalone;
    $('coreTab').setAttribute('aria-pressed',String(!standalone));
    $('soloTab').setAttribute('aria-pressed',String(standalone));
    if(standalone && !$('solo').srcdoc) $('solo').srcdoc=/*STANDALONE*/;
  }
  $('coreTab').onclick=()=>mode(false); $('soloTab').onclick=()=>mode(true);
  for(const [id,options] of [['listingSelect',E.listings],['customer',E.buyers],['agent',E.realtors]])
    $(id).innerHTML=options.map(o=>'<option value="'+o.id+'">'+esc(o.name)+'</option>').join('');
  $('listingSelect').onchange=()=>{
    const l=E.listings.find(x=>x.id===$('listingSelect').value);
    $('area').textContent=l.area; $('listing').textContent=l.id+' · '+l.beds+' beds';
  };
  $('listingSelect').onchange();
  $('slot').innerHTML=Array.from({length:16},(_,i)=>'<option>'+(10+Math.floor(i/2))+':'+(i%2?'30':'00')+'</option>').join('');
  $('slot').value='14:00';
  const selection=()=>({date:$('day').value,time:$('slot').value});
  const btn=(k,t,cls='')=>'<button data-op="'+k+'" class="'+cls+'">'+t+'</button>';
  const check=(title,pass,action)=>'<div class="line"><span>'+title+'</span>'+(pass?'<span class="pass">✓ Passed</span>':action)+'</div>';
  function card(a,i) {
    const v=desk.inspect(a), t=ShowingDesk.local(a.starts_at);
    const open=['pending_approval','approved'].includes(a.status), approved=a.status==='approved';
    const name=E.listings.find(l=>l.id===a.listing_ref).name, realtor=E.realtors.find(r=>r.id===a.agent).name;
    let controls='';
    if(open) {
      const wait='<small>Awaiting owner</small>';
      controls='<div class="checks">'+check('Owner approval',approved,btn('approve','Approve','primary'))+
        check('Calendar + travel',v.calendar && v.slot.ok,approved?btn('calendar','Run check'):wait)+
        check('Listing permission',v.listing,approved?btn('listing','Grant mock access'):wait)+'</div>'+
        (!v.slot.ok?'<p class="badge">'+esc(v.slot.reason)+'</p>':'')+
        '<div class="line"><small>CRM · '+(v.crm?'Acknowledged only':'No receipt')+'</small>'+
        (v.crm?'':btn('crm','Simulate CRM receipt'))+'</div>'+
        (v.ready?'<div class="actions">'+btn('confirm','Simulate confirmation','primary')+'</div>':'')+
        '<div class="actions">'+btn('counter','Counteroffer')+btn('reschedule','Reschedule')+
        (approved?'':btn('reject','Reject','danger'))+btn('cancel','Cancel','danger')+'</div>';
    } else if(a.status==='confirmed') {
      controls='<p class="muted">Preview only. Core allows cancellation only at this stage.</p><div class="actions">'+btn('cancel','Cancel','danger')+'</div>';
    }
    return '<article data-row="'+i+'"><div class="line"><span class="badge '+(v.simulated?'done':open?'':'closed')+'">'+
      esc(v.label)+'</span><small>Revision '+a.revision+' · '+esc(a.status)+'</small></div><h3>'+esc(name)+'</h3><b>'+
      esc(t.date)+' · '+esc(t.time)+' Toronto</b><p class="muted">'+esc(a.customer.full_name)+' with '+esc(realtor)+
      ' · '+esc(a.listing_ref)+'</p>'+controls+'<details><summary>Approval history</summary><pre>'+
      esc(JSON.stringify({id:a.id,approvals:a.approvals,history:a.history,delivery:a.delivery},null,2))+'</pre></details></article>';
  }
  function draw() {
    rendered=desk.rows().reverse();
    $('count').textContent='Requests ('+rendered.length+')';
    $('queue').innerHTML=rendered.map(card).join('')||
      '<div class="empty"><svg width="52" height="52" viewBox="0 0 52 52" fill="none" stroke="#37785e" stroke-width="2" aria-hidden="true"><rect x="6" y="9" width="40" height="37" rx="7"/><path d="M6 20H46M16 5V14M36 5V14M18 32H34M26 24V40"/></svg><h2>No requests yet</h2><p class="muted">Create a viewing to test owner approval, calendar availability, travel and listing permission.</p></div>';
    $('retry').disabled=!last;
    $('trace').textContent=desk.trace().map(x=>JSON.stringify(x,null,2)).join('\n\n')||'No activity yet.';
  }
  async function run(work,scroll=false) {
    if(busy) return;
    busy=true;
    const note=$('note'); note.className='';
    try {note.textContent=await work();}
    catch(error) {note.textContent=(error.status?error.status+' · ':'')+error.message;note.className='error';}
    finally {busy=false;draw();if(scroll || note.className) note.scrollIntoView({block:'nearest'});}
  }
  $('intake').onsubmit=e=>{
    e.preventDefault();
    run(async()=>{
      const input={eventId:Contract.uuid(),callId:Contract.uuid(),property:$('listingSelect').value,
        buyer:$('customer').value,realtor:$('agent').value,...selection()};
      await desk.submit(input); last=input;
      return 'Request recorded. A pending request does not reserve a slot in Core.';
    },true);
  };
  $('retry').onclick=()=>run(async()=>{
    const result=await desk.submit(last);
    return 'Duplicate intake ignored. Current status is '+result.detail.status+' · revision '+result.detail.revision+'.';
  },true);
  $('queue').onclick=e=>{
    const op=e.target.dataset.op;
    if(!op) return;
    const a=rendered[Number(e.target.closest('article').dataset.row)];
    run(async()=>{
      if(['calendar','listing','crm'].includes(op)) {
        const p=desk.issue(a,op);
        await desk.receive(p);
        if(op==='crm') return 'The CRM acknowledged the event. Booking status is unchanged.';
        return p.allowed?'Mock check passed for revision '+a.revision+'.':desk.inspect(a).slot.reason;
      }
      const result=await desk.act(a,op,selection());
      if(['counter','reschedule'].includes(op))
        return 'Core counteroffer created revision '+result.detail.revision+'. All checks reset.';
      return {approve:'Owner approved. Two mock provider checks are still required.',
        confirm:'Simulation complete. No real showing was booked.',cancel:'Cancelled. This record is closed.',
        reject:'Declined. This record is closed.'}[op];
    });
  };
  $('clear').onclick=()=>{if(!busy && confirm('Clear only the in-memory Core simulation?')) {
    desk=ShowingDesk.create();last=null;draw();$('note').textContent='Mock reset.';$('note').className='';
  }};
  draw();
})();
