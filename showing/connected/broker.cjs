'use strict';
// Per-window state. Only server-provided identities, record keys and transfer tags are authoritative.
const {isDeepStrictEqual:equal}=require('node:util');
const fail=code=>{throw Object.assign(new Error('Review unavailable'),{status:code});};
const requireState=(ok,status=409)=>{if(!ok)fail(status);};
const positive=n=>Number.isSafeInteger(n)&&n>0;
const date=t=>typeof t==='string' && /^\d{4}-\d\d-\d\dT.*(?:Z|[+-]\d\d:\d\d)$/.test(t) && Number.isFinite(Date.parse(t));
const roles=['alice','bob'];
const validRef=s=>typeof s==='string' && /^[a-zA-Z][\w.:~-]{0,99}$/.test(s) &&
  !/[a-f0-9]{24}|\d{7}|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}/i.test(s);
const format=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',year:'numeric',month:'short',
  day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'shortOffset'});

function inspect(r) {
  const i=r.integrity;
  requireState(i && equal(Object.keys(i).sort(),['generation','held','raised_at','reason']) && typeof i.held==='boolean' && Number.isSafeInteger(i.generation) &&
    i.generation>=0 && i.generation<r.revision && positive(r.revision) && r.confirmed===false);
  requireState(i.held ? i.generation>0 && i.reason==='delivery_mismatch' && date(i.raised_at) &&
    r.listing_ref===null && r.starts_at===null && r.assignee===null &&
    (r.status==='open' || r.resolution==='source_closed') :
    i.reason===null && i.raised_at===null);
  requireState(/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(r.review_id) &&
    ['manual_review','callback','viewing'].includes(r.kind) && date(r.created_at) &&
    ['open','assigned','resolved'].includes(r.status) && [null,...roles].includes(r.assignee) &&
    [null,'source_closed','referred','duplicate','handled'].includes(r.resolution) &&
    (r.kind==='viewing' ? positive(r.appointment_revision) : r.appointment_revision===null));
  if(r.listing_ref!==null || r.starts_at!==null)
    requireState(r.kind==='viewing' && validRef(r.listing_ref) && date(r.starts_at));
  return r;
}
function publicRow(row) {
  const {kind,status,assignee,revision,appointment_revision,source_status,starts_at,listing_ref,
    created_at,integrity,resolution}=inspect(row);
  requireState([null,'approved','pending_approval','confirmed','declined','cancelled','pending_review'].includes(source_status));
  return {kind,status,assignee,revision,appointment_revision,source_status,starts_at,listing_ref,
    created_at,integrity,resolution,confirmed:false};
}
function projection(t,r) {
  requireState(positive(r.appointment_revision) && typeof t.preview_tag==='string' && t.confirmed===false && t.simulation_only===true && t.revision===r.revision &&
    /^[a-f0-9]{64}$/.test(t.preview_tag) && t.current?.property===r.listing_ref &&
    t.current.starts_at===r.starts_at);
  function line(x,n) {
    requireState(x && positive(n) && x.appointment_revision===n && validRef(x.property) && date(x.starts_at));
    requireState(x.unit_status==='unknown' ? x.unit===null :
      x.unit_status==='known' && typeof x.unit==='string' && /^[A-Za-z0-9-]{1,8}$/.test(x.unit));
    return ['Property: '+x.property,'Unit: '+(x.unit??'Unavailable (unknown)'),
      'Time: '+format.format(new Date(x.starts_at))+' · America/Toronto'].join('\n');
  }
  const n=r.appointment_revision;
  const current=line(t.current,n);
  requireState(t.prior_status==='superseded' ? !!t.prior : t.prior_status==='unavailable' && t.prior===null);
  return ['SIMULATION ONLY · Customer confirmed=false','CURRENT REQUEST · Revision '+n,
    current,'No booking or access verified.','',t.prior ?
    'SUPERSEDED · DO NOT USE · Revision '+(n-1)+'\n'+line(t.prior,n-1) : 'Prior details: Unavailable'].join('\n');
}

function broker({core,business,reviewer,onEscalate}) {
  const writable=roles.includes(reviewer);
  let rows=[],selected=null,turn=0,draft=null,busy=false;
  async function queue() {
    const q=await core('/reviews?status=all');
    requireState(q.reviewer===reviewer && q.can_decide===writable && q.confirmed===false,403);
    const items=q.items.map(inspect);
    requireState(new Set(items.map(r=>r.review_id)).size===items.length);
    return items;
  }
  async function read(r) {
    const path='/reviews/'+r.review_id;
    const [d,a]=await Promise.all([core(path),core(path+'/audit')]);
    inspect(d);
    requireState(Object.keys(r).every(k=>equal(r[k],d[k])) && a.review_id===r.review_id &&
      a.entries.length===r.revision && a.entries.every((e,j)=>e.revision===j+1));
    let held=false,generation=0,needsRefresh=false;
    for(const e of a.entries) {
      if(e.action==='integrity_hold'){held=true;generation++;}
      if(e.action==='integrity_clear'){
        requireState(held && e.actor==='adjudicator');
        held=false; needsRefresh=true;
      }
      if(e.action==='source_changed')needsRefresh=false;
    }
    const last=a.entries.at(-1);
    requireState(last.status===r.status && last.assignee===r.assignee && last.resolution===r.resolution &&
      held===r.integrity.held && generation===r.integrity.generation);
    if(held)requireState(d.buyer===null && !d.disputed_fields.length);
    const audit=a.entries.map(({revision,actor,action,occurred_at})=>{
      requireState([...roles,'intake','voice','core','adjudicator'].includes(actor) && date(occurred_at) &&
        ['created','source_changed','source_closed','assign','resolve','reopen','integrity_hold','integrity_clear'].includes(action));
      return {revision,actor,action,occurred_at};
    });
    return {audit,needsRefresh:needsRefresh && r.kind==='viewing' && r.status!=='resolved'};
  }
  async function load(target) {
    draft=null;
    const [fresh,m]=await Promise.all([queue(),core('/review-metrics')]);
    for(const kind of ['viewing','callback','manual_review'])
      requireState(m[kind]===fresh.filter(r=>r.kind===kind && r.status!=='resolved').length);
    requireState(m.assigned===fresh.filter(r=>r.status==='assigned').length &&
      m.resolved===fresh.filter(r=>r.status==='resolved').length);
    const row=target ? fresh.find(r=>r.review_id===target.review_id) :
      fresh.find(r=>r.status!=='resolved') || fresh[0];
    if(target)requireState(row);
    const extra=row ? await read(row) : {};
    rows=fresh;selected=row;
    return {items:fresh.map(publicRow),position:fresh.indexOf(row),reviewer,writable,...extra,
      canEscalate:!!onEscalate && writable,turn:++turn,confirmed:false};
  }
  async function dispatch(data) {
    const {op}=data;
    const fields=['op'];
    if(op!=='load')fields.push('turn');
    if(op==='select')fields.push('position');
    if(op==='assign')fields.push('assignee');
    if(op==='resolve')fields.push('resolution');
    requireState(Object.keys(data).length===fields.length && fields.every(k=>Object.hasOwn(data,k)),422);
    if(op==='load')return load(selected);
    requireState(data.turn===turn && selected);
    if(op==='select'){
      requireState(Number.isInteger(data.position) && rows[data.position],422);
      return load(rows[data.position]);
    }
    requireState(writable,403);
    const r=selected;
    const current=(await queue()).find(v=>v.review_id===r.review_id);
    requireState(equal(current,r));
    const extra=await read(current);
    const path='/reviews/'+r.review_id;
    if(op==='escalate'){
      requireState(r.integrity.held && onEscalate,403);
      await onEscalate({business,review_id:r.review_id,revision:r.revision,generation:r.integrity.generation});
      return load(r);
    }
    requireState(!r.integrity.held);
    if(op==='preview' || op==='copy_check'){
      requireState(r.kind==='viewing' && r.status!=='resolved' && r.listing_ref && !extra.needsRefresh &&
        [null,reviewer].includes(r.assignee) && ['pending_approval','approved'].includes(r.source_status),403);
      const body={action:op,expected_revision:r.revision,expected_appointment_revision:r.appointment_revision};
      const previous=draft;
      draft=null;
      if(op==='copy_check'){
        requireState(previous && previous.turn===turn && previous.row===r && previous.reviewer===reviewer);
        body.preview_tag=previous.result.preview_tag;
      }
      const result=await core(path+'/transfer',body);
      const text=projection(result,r);
      if(op==='copy_check')requireState(equal(previous.result,result) && previous.text===text);
      else draft={turn,row:r,reviewer,result,text};
      return {turn,reviewer,revision:r.revision,appointment_revision:r.appointment_revision,text,confirmed:false};
    }
    draft=null;
    const body={action:op,expected_revision:r.revision};
    if(op==='assign'){
      requireState(r.status!=='resolved' && roles.includes(data.assignee) && data.assignee!==r.assignee,403);
      body.assignee=data.assignee;
    } else if(op==='resolve'){
      requireState(r.status==='assigned' && r.assignee===reviewer &&
        ['handled','duplicate','referred'].includes(data.resolution),403);
      body.resolution=data.resolution;
    } else requireState(op==='reopen' && r.status==='resolved' && r.resolution!=='source_closed',403);
    const after=inspect(await core(path+'/actions',body));
    requireState(after.review_id===r.review_id && after.revision===r.revision+1 &&
      equal(r.integrity,after.integrity) && after.appointment_revision===r.appointment_revision);
    return load(r);
  }
  return {queue,async run(data){
    requireState(!busy);
    busy=true;
    try {return await dispatch(data);}
    catch(error){draft=null;throw error;}
    finally {busy=false;}
  }};
}
module.exports={broker};
