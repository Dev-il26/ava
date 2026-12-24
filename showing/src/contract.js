// In-process transport. These public fixture strings have no authority anywhere.
const Contract = (() => {
  const demoNow = Date.parse('2026-12-23T21:00:00Z');
  const bytes = s => new TextEncoder().encode(s);
  const copy = x => JSON.parse(JSON.stringify(x));
  const token = (business, role) => ('public-example-' + business + '-' + role).padEnd(64, '0');
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const reject = (status,message) => { throw Object.assign(new Error(message),{status}); };
  const requireField = ok => { if (!ok) reject(422,'Invalid request fields'); };
  const exact = (obj,fields) => requireField(obj && typeof obj === 'object' &&
    !Array.isArray(obj) && Object.keys(obj).every(k=>fields.includes(k)));
  const ref = x => {
    requireField(typeof x === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9_:.~-]{0,99}$/.test(x.trim()));
    return x.trim();
  };
  function uuid() {
    const b = crypto.getRandomValues(new Uint8Array(16));
    b[6] = b[6] & 15 | 64;
    b[8] = b[8] & 63 | 128;
    return Array.from(b,(v,i)=>([4,6,8,10].includes(i)?'-':'')+v.toString(16).padStart(2,'0')).join('');
  }
  const validId = s => typeof s==='string' && /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(s);
  function instant(s) {
    requireField(typeof s==='string' && /^\d{4}-\d\d-\d\dT([01]\d|2[0-3]):[0-5]\d(:00(\.0+)?)?(Z|[+-]\d\d:\d\d)$/.test(s));
    const v=Date.parse(s);
    requireField(Number.isFinite(v) && v%1800000===0 &&
      new Date(s.slice(0,10)+'T00:00Z').toISOString().slice(0,10)===s.slice(0,10));
    return new Date(v).toISOString();
  }
  function intake(d) {
    exact(d,['event_id','call_id','source','buyer','listing_ref','agent','slots']);
    const b=d.buyer;
    exact(b,['full_name','phone','email']);
    requireField(typeof b.full_name==='string' && /^[^\x00-\x1f]{2,100}$/u.test(b.full_name.trim()) &&
      typeof b.phone==='string' && /^\+[1-9][0-9]{7,14}$/.test(b.phone.trim()));
    requireField(b.email==null || (typeof b.email==='string' && b.email.trim().length<=254 &&
      /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(b.email.trim())));
    requireField(['fixture','vapi-adapter','local-adapter'].includes(d.source));
    requireField(Array.isArray(d.slots) && d.slots.length>=1 && d.slots.length<=3);
    const slots=d.slots.map(instant);
    requireField(new Set(slots).size===slots.length);
    return {event_id:ref(d.event_id),call_id:ref(d.call_id),source:d.source,
      buyer:{full_name:b.full_name.trim(),phone:b.phone.trim(),email:b.email==null?null:b.email.trim().toLowerCase()},
      listing_ref:ref(d.listing_ref),agent:ref(d.agent),slots};
  }
  const allowed = {pending_approval:['approve','decline','counteroffer','cancel','escalate'],
    approved:['confirm','counteroffer','cancel'], confirmed:['cancel'], cancelled:[], declined:[]};
  function decision(d) {
    exact(d,['event_id','approval_id','action','starts_at']);
    requireField(validId(d.approval_id) && ['approve','decline','counteroffer','confirm','cancel','escalate'].includes(d.action));
    requireField((d.action==='counteroffer')===(d.starts_at!=null));
    return {event_id:ref(d.event_id),approval_id:d.approval_id.toLowerCase(),action:d.action,
      starts_at:d.starts_at==null?null:instant(d.starts_at)};
  }
  async function mac(business,stamp,raw) {
    const key=await crypto.subtle.importKey('raw',bytes(token(business,'hook')),
      {name:'HMAC',hash:'SHA-256'},false,['sign']);
    const buffer=await crypto.subtle.sign('HMAC',key,bytes(business+'.'+stamp+'.'+raw));
    return Array.from(new Uint8Array(buffer),x=>x.toString(16).padStart(2,'0')).join('');
  }
  async function signed(business,body,now=demoNow) {
    const raw=JSON.stringify(body), stamp=String(Math.floor(now/1000));
    return {method:'POST',path:'/v1/'+business+'/webhooks/viewing',raw,
      headers:{'Content-Type':'application/json','X-Ava-Timestamp':stamp,'X-Ava-Signature':await mac(business,stamp,raw)}};
  }
  function owner(business,id,data) {
    return {method:data?'POST':'GET',path:'/v1/'+business+'/appointments/'+id+(data?'/actions':''),
      headers:{Authorization:'Bearer '+token(business,'owner'),'Content-Type':'application/json'},
      raw:data?JSON.stringify(data):''};
  }
  function current(row) {
    const matches=row.approvals.filter(a=>a.revision===row.revision && a.starts_at===row.starts_at &&
      a.business_id===row.business_id && a.appointment_id===row.id);
    if(matches.length!==1) reject(409,'Missing or ambiguous approval for current slot');
    return matches[0];
  }
  // Only the appointment fields used by the desk are projected. No persistent store.
  function mock(clock=()=>demoNow, blocked=[]) {
    const rows=new Map(), receipts=new Map(), calls=new Set(), customers=new Map();
    function approval(a) {
      a.approvals.push({id:uuid(),appointment_id:a.id,business_id:a.business_id,revision:a.revision,
        starts_at:a.starts_at,status:'pending',source:null,decided_at:null,created_at:new Date(clock()).toISOString()});
    }
    function command(business,target,d) {
      const key=business+'/'+d.event_id, canonical=JSON.stringify([target,d]), old=receipts.get(key);
      if(old) {
        if(old.canonical!==canonical) reject(409,'An event ID cannot be reused for different content');
        return {...old.out,duplicate:true};
      }
      let a,prev=null,extra={},action='requested';
      const now=clock(), at=new Date(now).toISOString();
      if(target==='intake') {
        if(d.slots.some(t=>Date.parse(t)<=now)) reject(422,'All requested times must be in the future');
        const callKey=business+'/'+d.call_id, customerKey=business+'/'+d.buyer.phone;
        if(calls.has(callKey)) reject(409,'Call already processed or time slot occupied');
        const existing=customers.get(customerKey);
        const customer={...d.buyer,id:existing?existing.id:uuid(),business_id:business,
          email:d.buyer.email || (existing && existing.email) || null};
        extra={customer_created:!existing,customer_id:customer.id};
        a={id:uuid(),business_id:business,listing_ref:d.listing_ref,agent:d.agent,starts_at:d.slots[0],
          alternatives:d.slots.slice(1),revision:1,status:'pending_approval',tz:'America/Toronto',
          call_id:uuid(),customer,approvals:[],history:[]};
        a.call={id:a.call_id,external_id:d.call_id,source:d.source,customer_id:customer.id,business_id:business};
        approval(a);
        calls.add(callKey); customers.set(customerKey,customer);
      } else {
        a=read(business,target);
        const r=current(a);
        if(d.approval_id!==r.id) reject(409,'Approval refers to a superseded slot');
        prev=a.status; action=d.action;
        if(!allowed[prev].includes(action)) reject(409,'Action is unavailable in the current state');
        if(['approve','confirm'].includes(action) && Date.parse(a.starts_at)<=now) reject(409,'Slot expired');
        if(action==='counteroffer' && (Date.parse(d.starts_at)<=now || d.starts_at===a.starts_at))
          reject(409,'A different future time is required');
        if(action==='confirm') {
          if(r.status!=='approved' || blocked.includes(a.starts_at)) reject(409,'Calendar or approval check failed');
          if([...rows.values()].some(b=>b.business_id===business && b.agent===a.agent &&
             b.starts_at===a.starts_at && b.status==='confirmed')) reject(409,'Call already processed or time slot occupied');
        }
        if(action==='escalate') {
          if(a.follow_up.status!=='scheduled' || Date.parse(a.follow_up.due_at)>now)
            reject(409,'Follow-up is not due or already escalated');
          a.task.next_action='contact_realtor'; a.follow_up.status='escalated';
        } else {
          a.status={approve:'approved',decline:'declined',confirm:'confirmed',cancel:'cancelled',counteroffer:'pending_approval'}[action];
          if(action!=='confirm' && (action!=='cancel'||r.status==='pending')) {
            r.status=({counteroffer:'superseded',cancel:'withdrawn'})[action]||a.status;
            r.source='local_owner'; r.decided_at=at;
          }
          if(action==='counteroffer') {a.starts_at=d.starts_at; a.revision++; approval(a);}
        }
      }
      if(action!=='escalate') {
        const open=['pending_approval','approved'].includes(a.status), cancelled=a.status==='cancelled';
        const due_at=new Date(Math.min(now+1800000,Date.parse(a.starts_at))).toISOString();
        a.task={owner_ref:a.agent,due_at,status:open?'open':cancelled?'cancelled':'done',
          next_action:open?(a.status==='approved'?'check_and_confirm':'obtain_approval'):'none'};
        a.follow_up={due_at,status:open?'scheduled':cancelled?'cancelled':'resolved'};
        a.updated_at=at;
      }
      a.history.push({action,prior_state:prev,new_state:a.status,revision:a.revision,
        occurred_at:at,actor:prev?'local_owner':'signed_hook'});
      a.delivery={status:'preview_only',provider:'template'};
      const out={business,appointment_id:a.id,approval_id:current(a).id,revision:a.revision,
        status:a.status,duplicate:false,...extra};
      rows.set(a.id,a); receipts.set(key,{canonical,out});
      return copy(out);
    }
    function read(business,id) {
      const a=rows.get(id);
      if(!a || a.business_id!==business) reject(404,'Appointment not found');
      return copy({...a,customer:customers.get(business+'/'+a.customer.phone)});
    }
    async function handle({method,path,headers={},raw=''}) {
      const parts=/^\/v1\/([^/]+)\/(webhooks\/viewing|appointments\/([^/]+)(\/actions)?)$/.exec(path);
      if(!parts) reject(404,'Not found');
      const [,business,route,id,actions]=parts;
      const h=Object.fromEntries(Object.entries(headers).map(([k,v])=>[k.toLowerCase(),v]));
      const known=['harbour','cedar'].includes(business);
      if(route==='webhooks/viewing') {
        if(method!=='POST') reject(405,'Method not allowed');
        if((h['content-type']||'').split(';')[0].trim()!=='application/json') reject(415,'JSON required');
        const stamp=h['x-ava-timestamp'];
        if(!known || !/^\d{1,12}$/.test(stamp) || Math.abs(Math.floor(clock()/1000)-Number(stamp))>300)
          reject(401,'Invalid signature or time');
        if(bytes(raw).length>16384) reject(413,'Payload too large');
        if(h['x-ava-signature']!==await mac(business,stamp,raw)) reject(401,'Invalid signature or time');
      } else {
        if(!known || h.authorization!=='Bearer '+token(business,'owner')) reject(401,'Invalid business credentials');
        requireField(validId(id));
        if(method!==(actions?'POST':'GET')) reject(405,'Method not allowed');
        if(!actions) return read(business,id.toLowerCase());
      }
      let d;
      try { d=JSON.parse(raw); } catch { reject(422,'Invalid JSON'); }
      return command(business,id?id.toLowerCase():'intake',id?decision(d):intake(d));
    }
    return {handle};
  }
  return {demoNow,uuid,own,copy,reject,instant,signed,owner,current,mock};
})();
if(typeof module!=='undefined') module.exports=Contract;
