// Show only public synthetic credentials to the isolated Python compatibility test on stdout.
const C=require('../src/contract'),D=require('../src/desk'),f=require('./fixtures.json');
(async()=>{
 const mock=C.mock(),packets=[];
 const d=D.create('harbour',{handle:async packet=>{
   const response=await mock.handle(packet);packets.push({packet,response});return response;
 }});
 const a=(await d.submit(f.intake)).detail;
 const b=(await d.act(a,'approve')).detail;
 const c=(await d.act(b,'reschedule',f.revision)).detail;
 const next=(await d.act(c,'approve')).detail;
 for(const kind of ['calendar','listing']) await d.receive(d.issue(next,kind));
 const done=(await d.act(next,'confirm')).detail;
 await d.act(done,'cancel');
 const other=(await d.submit(f.west)).detail;
 await d.act(other,'reject');
 const states={pending_approval:[],approved:[],confirmed:[],declined:[],cancelled:[]};
 const matrix=[];
 for(const status of Object.keys(states)){
   for(const action of ['approve','decline','confirm','counteroffer','cancel','escalate']){
     const m=C.mock(),raw=await m.handle(await C.signed('harbour',D.request(f.intake)));
     const command=action=>m.handle(C.owner('harbour',raw.appointment_id,{approval_id:raw.approval_id,
       action,event_id:C.uuid(),...(action==='counteroffer'?{starts_at:'2026-12-29T21:00:00Z'}:{})}));
     if(['approved','confirmed'].includes(status)) await command('approve');
     if(status==='confirmed') await command('confirm');
     if(status==='declined') await command('decline');
     if(status==='cancelled') await command('cancel');
     let result;
     try{const r=await command(action);result=[200,r.status,r.revision];}catch(e){result=[e.status];}
     matrix.push({status,action,result});
   }
 }
 process.stdout.write(JSON.stringify({packets,matrix,clock:C.demoNow/1000}));
})().catch(e=>{console.error(e);process.exitCode=1});
