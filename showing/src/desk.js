const ShowingDesk = ((E,C) => {
  const format=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',year:'numeric',
    month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  function local(iso) {
    const p=Object.fromEntries(format.formatToParts(new Date(iso)).map(x=>[x.type,x.value]));
    return {date:p.year+'-'+p.month+'-'+p.day,time:p.hour+':'+p.minute};
  }
  function toronto(date,time) {
    // Only unambiguous modern Toronto slots. Never trust the workstation zone.
    const matches=[4,5].map(h=>date+'T'+time+':00-0'+h+':00').filter(t=>{
      if(!Number.isFinite(Date.parse(t))) return false;
      const a=local(t); return a.date===date && a.time===time;
    });
    if(matches.length!==1) C.reject(422,'Choose an unambiguous Toronto date and time');
    C.instant(matches[0]); return matches[0];
  }
  const phones={b1:'+19055550177',b2:'+19055550178'};
  function request(e) {
    const buyer=E.buyers.find(b=>b.id===e.buyer);
    if(!buyer || !E.realtors.some(r=>r.id===e.realtor) || !E.listings.some(l=>l.id===e.property))
      C.reject(422,'Choose a fictional buyer, realtor and listing');
    return {event_id:e.eventId,call_id:e.callId || e.eventId,source:'fixture',
      buyer:{full_name:buyer.name,phone:phones[e.buyer],email:e.buyer+'@example.invalid'},
      listing_ref:e.property,agent:e.realtor,slots:[toronto(e.date,e.time)]};
  }
  function binding(a) {
    return {business:a.business_id,appointment_id:a.id,listing_ref:a.listing_ref,
      agent:a.agent,starts_at:a.starts_at,ends_at:new Date(Date.parse(a.starts_at)+1800000).toISOString(),
      revision:a.revision,approval_id:C.current(a).id};
  }
  const account=(kind,b)=>[b.business,kind,kind==='listing'?b.listing_ref:kind==='calendar'?b.agent:'events'].join('/');
  function validProof(p,kind,b,now) {
    return !!p && same(b,p) && p.kind===kind && p.source==='fixture-'+kind &&
      p.authorized===true && p.allowed===true && p.account===account(kind,b) &&
      typeof p.provider_ref==='string' && p.provider_ref.length>0 &&
      Number.isFinite(p.checked_at) && Number.isFinite(p.expires_at) && p.checked_at<=now && now<p.expires_at &&
      (kind!=='calendar' || (p.travel===true && p.available===true));
  }
  const same=(a,b)=>Object.keys(a).every(k=>a[k]===b[k]);
  const closed=a=>['cancelled','declined'].includes(a.status);
  const fixture=a=>({id:a.id,property:a.listing_ref,realtor:a.agent,
    buyer:Object.keys(phones).find(b=>phones[b]===a.customer.phone),...local(a.starts_at),status:'confirmed'});
  function availability(rows,a) {
    const r=fixture(a);
    const occupied=rows.filter(x=>x.status==='confirmed' && x.business_id===a.business_id).map(fixture);
    // Include the original engine's fixed Morgan conflict in travel calculations too.
    if(r.realtor==='r1' && r.date==='2026-12-29' && ['10:30','11:30'].includes(r.time))
      return {ok:false,reason:'Travel conflicts with Morgan’s 11:00 fixture.'};
    return E.availability({requests:occupied},r,a.id);
  }
  function create(business='harbour',transport=C.mock(),clock=()=>C.demoNow) {
    const views=new Map(), evidence=new Map(), issued=new Map(), received=new Map(), log=[];
    let sequence=0;
    const rows=()=>Array.from(views.values()).map(C.copy);
    const rootKey=b=>JSON.stringify(b);
    async function wire(packet) {
      const entry={method:packet.method,path:packet.path,body:packet.raw?JSON.parse(packet.raw):null};
      try {
        const reply=await transport.handle(packet);
        log.unshift({...entry,code:200,status:reply.status,duplicate:reply.duplicate,revision:reply.revision});
        return reply;
      } catch(err) {
        log.unshift({...entry,code:err.status || 503,message:err.message}); throw err;
      }
    }
    async function refresh(id) {
      const a=await wire(C.owner(business,id));
      if(a.business_id!==business || a.id!==id) C.reject(409,'Unexpected appointment identity');
      C.current(a);
      const prior=views.get(id);
      if(prior && (closed(prior) && a.status!==prior.status || a.revision<prior.revision ||
        a.history.length<prior.history.length)) C.reject(409,'Older detail ignored');
      if(prior && (closed(a)||!same(binding(prior),binding(a)))) evidence.delete(rootKey(binding(prior)));
      views.set(id,C.copy(a)); return a;
    }
    async function commit(packet) {
      const receipt=await wire(packet);
      // A duplicate receipt can describe any earlier state, including before cancellation.
      return {receipt,detail:await refresh(receipt.appointment_id)};
    }
    const submit=async e=>commit(await C.signed(business,request(e),clock()));
    function inspect(a) {
      // Projections must never re-enable a stale card retained by the caller.
      const latest=views.get(a.id);
      if(!latest || !same(binding(latest),binding(a)) || latest.status!==a.status)
        C.reject(409,'Stale card. Refresh appointment.');
      const b=binding(a), stored=evidence.get(rootKey(b))||{};
      const valid=k=>{
        const p=stored[k];
        return validProof(p,k,b,clock());
      };
      const calendar=valid('calendar'), listing=valid('listing'), crm=valid('crm');
      const slot=availability(rows(),a);
      const ready=a.status==='approved' && C.current(a).status==='approved' && calendar && listing &&
        slot.ok && Date.parse(a.starts_at)>clock();
      const simulated=a.status==='confirmed' && stored.gated===true && C.current(a).status==='approved' && calendar && listing;
      return {calendar,listing,crm,ready,simulated,slot,actualConfirmed:false,
        label:closed(a)?a.status:simulated?'Simulated confirmation':
          a.status==='confirmed'?'Unverified Core status':ready?'Ready to simulate':'Pending checks'};
    }
    // A local event issuer substitutes for provider identity. No network ingress or user-supplied assertions.
    function issue(a,kind,allow=true) {
      if(!['calendar','listing','crm'].includes(kind)) C.reject(422,'Unknown fixture');
      if(kind!=='crm' && a.status!=='approved') C.reject(409,'Owner approval required first');
      const slot=availability(rows(),a);
      const b=binding(a), now=clock();
      // Five minutes is a demonstration lifetime only. It is not Core's webhook tolerance.
      const p={...b,event_id:C.uuid(),sequence:++sequence,kind,source:'fixture-'+kind,
        account:account(kind,b),provider_ref:'mock-'+C.uuid(),checked_at:now,expires_at:now+300000,
        authorized:true,allowed:allow===true};
      if(kind==='calendar') Object.assign(p,{travel:slot.ok,available:slot.ok,allowed:allow===true && slot.ok});
      issued.set(p.event_id,C.copy(p)); return p;
    }
    async function receive(event) {
      const p=issued.get(event.event_id);
      if(!p || Object.keys(event).length!==Object.keys(p).length || !same(p,event)) C.reject(401,'Unknown or changed fixture');
      const a=await refresh(p.appointment_id);
      if(received.has(p.event_id)) return {duplicate:true,detail:a};
      if(clock()<p.checked_at || clock()>=p.expires_at || !same(binding(a),p) || closed(a) || a.status==='confirmed') C.reject(409,'Stale or closed fixture');
      if(p.kind!=='crm' && a.status!=='approved') C.reject(409,'Owner approval required first');
      const key=rootKey(binding(a)), stored=evidence.get(key)||{};
      if(stored[p.kind] && stored[p.kind].sequence>p.sequence) C.reject(409,'Older fixture cannot override newer evidence');
      stored[p.kind]=C.copy(p); evidence.set(key,stored); received.set(p.event_id,true);
      log.unshift({fixture:p.kind,proof:C.copy(p)});
      return {duplicate:false,detail:a};
    }
    async function act(snapshot,type,options={}) {
      const mapping={approve:'approve',reject:'decline',counter:'counteroffer',reschedule:'counteroffer',
        cancel:'cancel',confirm:'confirm'};
      if(!C.own(mapping,type)) C.reject(422,'Unsupported Core operation');
      const before=binding(snapshot), a=await refresh(snapshot.id);
      if(!same(before,binding(a))) C.reject(409,'Stale revision. Review the latest slot.');
      const d={action:mapping[type],approval_id:before.approval_id,event_id:options.eventId || C.uuid()};
      if(d.action==='counteroffer') {
        if(a.status==='confirmed') C.reject(409,'Core v0.1 cannot move a confirmed appointment');
        d.starts_at=toronto(options.date,options.time);
      }
      if(type==='confirm' && !inspect(a).ready)
        C.reject(409,'Current owner approval, calendar, travel and listing permission required');
      const result=await commit(C.owner(business,a.id,d));
      if(type==='confirm' && !result.receipt.duplicate && result.detail.status==='confirmed' &&
         same(before,binding(result.detail))) {
        evidence.get(rootKey(before)).gated=true;
      }
      return result;
    }
    // Serialize within this desk so adjacent slots both cannot pass before either write is visible.
    // Cross-client travel locking must be implemented at the authoritative service.
    let tail=Promise.resolve();
    function enqueue(operation) {
      return (...args)=>{
        const input=C.copy(args);
        const result=tail.then(()=>operation(...input));
        tail=result.catch(()=>{});
        return result;
      };
    }
    return {rows,submit:enqueue(submit),inspect,issue,receive:enqueue(receive),
      act:enqueue(act),refresh:enqueue(refresh),trace:()=>C.copy(log)};
  }
  return {create,request,local,toronto,binding,availability,validProof};
})(typeof module==='undefined'?AvaEngine:require('../standalone/engine'),
   typeof module==='undefined'?Contract:require('./contract'));
if(typeof module!=='undefined') module.exports=ShowingDesk;
