(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const toronto=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',dateStyle:'medium',timeStyle:'short'});
  const when=t=>toronto.format(new Date(t))+' ET';
  const button=(op,label,cls='')=>'<button class="'+cls+'" data-op="'+op+'">'+label+'</button>';
  const name=(list,id)=>list.find(x=>x.id===id)?.name || id;
  const labels={pending_approval:'Awaiting approval', approved:'Approved · unverified',
    cancelled:'Cancelled', declined:'Declined', confirmed:'Simulation only'};
  const selection=()=>({listing:$('listingSelect').value,buyer:$('customer').value,
    realtor:$('agent').value, day:$('day').value,start:$('slot').value});
  let selected=null, last=null, busy=false;
  // Only the currently rendered detail and one retry intent live in memory.
  function mode(solo){
    $('mock').hidden=solo;$('solo').hidden=!solo;
    $('coreTab').setAttribute('aria-pressed',String(!solo));$('soloTab').setAttribute('aria-pressed',String(solo));
    if(solo && !$('solo').srcdoc) $('solo').srcdoc=/*STANDALONE*/;
    if(!solo) load(selected?.id);
  }
  $('coreTab').onclick=()=>mode(false);$('soloTab').onclick=()=>mode(true);
  for(const [id,list] of [['listingSelect',listings],['customer',buyers],['agent',realtors]])
    $(id).innerHTML=list.map(x=>'<option value="'+x.id+'">'+esc(x.name)+'</option>').join('');
  $('listingSelect').onchange=()=>{
    const l=listings.find(x=>x.id===$('listingSelect').value);
    $('area').textContent=l.area;$('listing').textContent=l.id+' · '+l.beds+' beds';
  };
  $('listingSelect').onchange();
  $('slot').innerHTML=Array.from({length:16},(_,i)=>'<option>'+(10+Math.floor(i/2))+':'+(i%2?'30':'00')+'</option>').join('');
  $('slot').value='14:00';
  const next=new Date(Date.now()+7*86400000);
  while([0,6].includes(next.getUTCDay()))next.setUTCDate(next.getUTCDate()+1);
  $('day').value=next.toISOString().slice(0,10);
  async function api(path,body){
    const headers={'X-AVA-Desk':'lab-v3'};
    if(body) headers['Content-Type']='application/json';
    const response=await fetch('/desk/'+path,{method:body?'POST':'GET',headers,cache:'no-store',
      redirect:'error',body:body?JSON.stringify(body):undefined});
    const data=await response.json();
    if(data.confirmed!==false)throw Error('Unexpected response. Reread Core.');
    if(!response.ok && response.status!==409)throw Error(response.status+' · '+data.error);
    return data;
  }
  function display(a,checks){
    selected=a;
    if(!a){$('selected').textContent='No open requests. Create one or reload the queue.';return;}
    const active=['pending_approval','approved'].includes(a.status);
    const approved=a.status==='approved';
    let actions=button('read','Reread detail');
    if(active){
      actions+=approved?button('confirm','Check providers','primary')+button('refresh','Refresh approval'):
        button('approve','Approve','primary')+button('decline','Decline','danger');
      actions+=button('counteroffer','Counteroffer')+button('amendment','Replace details');
    }
    if(active || a.status==='confirmed') actions+=button('cancel','Cancel','danger');
    const block=checks?'<p class="ui-error">Unverified · Calendar and travel: '+esc(checks.realtor_calendar)+
      ' · Listing: '+esc(checks.listing_side)+'</p>':'';
    $('selected').innerHTML='<article data-id="'+esc(a.id)+'" data-revision="'+a.revision+'" data-status="'+esc(a.status)+'">'+
      '<div class="line"><span class="badge">'+esc(labels[a.status])+'</span><small>Revision '+a.revision+
      ' · Input '+a.input_revision+'</small></div><h3>'+esc(name(listings,a.listing_ref))+'</h3><b>'+
      esc(when(a.starts_at))+' · 30 min</b><p>'+esc(a.buyer)+' with '+esc(name(realtors,a.agent))+'</p>'+
      '<p class="muted">'+esc(a.listing_ref)+' · '+esc(a.id)+'</p>'+
      (a.owner_deadline?'<p class="muted">Owner approval expires '+esc(when(a.owner_deadline))+'</p>':'')+block+
      '<p class="muted">No real showing is confirmed.</p><div class="actions">'+actions+'</div>'+
      '<details><summary>Current approval and history</summary><pre>'+esc(JSON.stringify({approval_id:a.approval_id,
        confirmed:false,history:a.history},null,2))+'</pre></details></article>';
  }
  function queue(items,id){
    $('count').textContent='Open requests ('+items.length+')';
    $('queue').innerHTML=items.map(r=>'<button class="item" aria-pressed="'+(id===r.id)+'" data-id="'+esc(r.id)+'">'+
      esc(name(listings,r.listing_ref))+' · '+esc(when(r.starts_at))+
      '<small>'+esc(labels[r.status])+' · Revision '+r.revision+'</small></button>').join('');
  }
  async function reread(id,result={}){
    let items=(await api('queue')).items;
    id=id || items[0]?.id;
    const a=id?await api('appointments/'+id):null;
    if(a && a.id!==id)throw Error('Appointment identity mismatch');
    const row=items.find(x=>x.id===id);
    if(row && (row.approval_id!==a.approval_id || row.status!==a.status || row.revision!==a.revision))
      items=(await api('queue')).items;
    const matches=a && result.detail?.id===id && a.approval_id===result.detail.approval_id &&
      a.revision===result.detail.revision && a.status===result.detail.status;
    queue(items,id);display(a,matches?result.checks:null);
    if(result.error) return '409 · '+(matches && result.checks?'Provider verification required. No booking.':
      result.reason || result.error);
    if(result.duplicate) return 'Duplicate ignored. Showing the latest Core detail.';
    return 'Core reread complete. No calls, messages or real bookings.';
  }
  async function run(work){
    if(busy)return;
    busy=true;$('mock').inert=true;
    try{
      const message=await work();
      $('note').className=message.startsWith('409')?'error':'';
      $('note').textContent=message;
    } catch(error){
      selected=null;$('queue').replaceChildren();$('count').textContent='Queue unavailable';
      $('selected').textContent='Reread Core before acting.';$('note').className='error';
      $('note').textContent=error.message;
    } finally {
      busy=false;$('mock').inert=false;$('retry').disabled=!last;
    }
  }
  const load=id=>run(()=>reread(id));
  $('lookupForm').onsubmit=e=>{
    e.preventDefault();
    const id=$('lookupId').value.trim().toLowerCase();
    if(!/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(id)){
      $('note').textContent='Enter a complete Core appointment UUID.';return;
    }
    load(id);
  };
  $('clear').onclick=()=>load(selected?.id);
  $('queue').onclick=e=>{const item=e.target.closest('[data-id]');if(item)load(item.dataset.id)};
  async function send(input){
    const result=await api('viewings',input);
    return reread(result.detail?.id,result);
  }
  $('intake').onsubmit=e=>{
    e.preventDefault();
    run(()=>{last={event_id:crypto.randomUUID(),call_id:crypto.randomUUID(),selection:selection()};return send(last)});
  };
  $('retry').onclick=()=>run(()=>send(last));
  $('selected').onclick=e=>{
    const op=e.target.dataset.op,a=selected;
    if(!op || !a)return;
    if(op==='read')return load(a.id);
    if(op==='amendment' && !confirm('Replace buyer, listing, realtor and all slots with the current form? This resets approval.'))return;
    run(async()=>{
      const body={event_id:crypto.randomUUID(),approval_id:a.approval_id,revision:a.revision,input_revision:a.input_revision};
      const path='appointments/'+a.id+'/';
      if(op==='amendment')body.selection=selection();
      else {
        body.action=op;
        if(op==='counteroffer')body.slot={day:$('day').value,start:$('slot').value};
      }
      const result=await api(path+(op==='amendment'?op:'actions'),body);
      return reread(a.id,result);
    });
  };
  load();
})();
