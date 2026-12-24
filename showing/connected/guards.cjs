// Local negative contract checks only. Corrupt one synthetic boundary at a time.
'use strict';
const assert=require('node:assert/strict');
const {broker}=require('./broker.cjs');
const time='2032-02-03T19:00:00Z';
const record={
  kind:'viewing',review_id:'00000000-0000-4000-8000-000000000001',status:'open',assignee:null,
  revision:1,created_at:time,listing_ref:'DEMO-UNIT-3',starts_at:time,appointment_revision:1,
  source_status:'pending_approval',resolution:null,confirmed:false,
  integrity:{generation:0,held:false,reason:null,raised_at:null}
};
const audit={actor:'core',action:'created',occurred_at:time,revision:1,status:'open',assignee:null,resolution:null};
async function negative(fault){
  let copies=0;
  const core=async(path,body)=>{
    const item=structuredClone(record);
    if(path.startsWith('/reviews?')){
      if(fault==='missing queue')delete item.integrity;
      if(fault==='mixed flags')item.integrity.held=true;

      return {items:[item],reviewer:'alice',can_decide:true,confirmed:false};
    }
    if(path==='/review-metrics')return {viewing:1,manual_review:0,callback:0,assigned:0,resolved:0};
    if(path.endsWith('/audit'))return {review_id:item.review_id,entries:[fault==='audit mismatch'?{...audit,action:'integrity_hold'}:audit]};
    if(path.endsWith('/actions')){
      delete item.integrity;
      return {...item,revision:2,assignee:'alice',status:'assigned'};
    }
    if(path.endsWith('/transfer')){
      if(body.action==='copy_check')copies++;
      return {confirmed:false,simulation_only:true,revision:1,
        preview_tag:(copies && fault==='changed tag'?'b':'a').repeat(64),
        current:{property:item.listing_ref,unit_status:'known',unit:copies && fault==='changed projection'?'4':'3',starts_at:time,appointment_revision:1},
        prior_status:'unavailable',prior:null};
    }
    if(fault==='missing detail')delete item.integrity;
    return item;
  };
  const desk=broker({core,business:'harbour',reviewer:'alice'});
  if(fault.startsWith('missing ') && fault!=='missing action' || fault==='mixed flags' || fault==='audit mismatch')
    return assert.rejects(desk.run({op:'load'}),{status:409});
  const {turn}=await desk.run({op:'load'});
  if(fault==='missing action')return assert.rejects(desk.run({op:'assign',turn,assignee:'alice'}),{status:409});
  await desk.run({op:'preview',turn});
  await assert.rejects(desk.run({op:'copy_check',turn}),{status:409});
  assert.equal(copies,1);
}
(async()=>{
  for(const fault of ['missing queue','missing detail','missing action','mixed flags','audit mismatch','changed tag','changed projection'])
    await negative(fault);
  console.log('PASS seven local negative guards');
})().catch(()=>{console.error('FAIL local negative guard');process.exitCode=1;});
