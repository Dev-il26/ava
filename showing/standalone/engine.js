
const AvaEngine=(()=>{
const listings=[{id:"FIC-HAM-100",name:"Alder Loft",area:"Downtown Hamilton",price:589000,zone:"downtown",beds:2},{id:"FIC-HAM-200",name:"Juniper Terrace",area:"Westdale",price:749000,zone:"west",beds:3},{id:"FIC-HAM-300",name:"Maple Ridge House",area:"Hamilton Mountain",price:699000,zone:"mountain",beds:3}];
const buyers=[{id:"b1",name:"Jamie Example"},{id:"b2",name:"Rowan Sample"}],realtors=[{id:"r1",name:"Morgan Demo"},{id:"r2",name:"Avery Example"}];
const travel={downtown:{downtown:10,west:20,mountain:25},west:{downtown:20,west:10,mountain:30},mountain:{downtown:25,west:30,mountain:10}};
const minutes=t=>{const m=/^(\d{2}):(\d{2})$/.exec(t||"");return m&&+m[1]<24&&+m[2]<60?(+m[1]*60 + +m[2]):NaN};
const clone=x=>JSON.parse(JSON.stringify(x));
function initial(){return {version:1,requests:[],events:{},history:[],sequence:0};}
const active=r=>["pending","seller_approved","confirmed"].includes(r.status);
function availability(s,e,ignore=null){let l=listings.find(x=>x.id===e.property),start=minutes(e.time),day=new Date(e.date+"T12:00:00Z");if(!l||!buyers.some(x=>x.id===e.buyer)||!realtors.some(x=>x.id===e.realtor)||!/^\d{4}-\d{2}-\d{2}$/.test(e.date||"")||!Number.isFinite(+day)||day.toISOString().slice(0,10)!==e.date||!Number.isFinite(start))return {ok:false,reason:"Clarify the listing, person, date and time."};if(start<600||start>1050||start%30!==0)return {ok:false,reason:"Showing hours are 10:00–18:00 on half-hour slots."};if([0,6].includes(day.getUTCDay()))return {ok:false,reason:"Demo office is closed on weekends."};if(e.property==="FIC-HAM-200"&&start>=720&&start<780)return {ok:false,reason:"Seller is unavailable 12:00–13:00."};if(e.realtor==="r1"&&e.date==="2026-12-29"&&start===660)return {ok:false,reason:"Realtor has an existing appointment at 11:00."};
for(const r of s.requests.filter(r=>r.id!==ignore&&active(r)&&r.date===e.date)){let other=minutes(r.time),gap=Math.max(start,other)-Math.min(start,other)-30;if(r.property===e.property&&gap<0)return {ok:false,reason:"Listing already has a hold or appointment."};if(r.buyer===e.buyer&&gap<0)return {ok:false,reason:"Buyer has a conflicting showing."};if(r.realtor===e.realtor){let tz=listings.find(x=>x.id===r.property).zone,buffer=travel[l.zone][tz];if(gap<buffer)return {ok:false,reason:"Realtor needs "+buffer+" minutes between these locations."}}}return {ok:true,reason:"Buyer, seller, listing and realtor available. Mock travel buffers included."};}
function apply(source,event,clock=()=>new Date().toISOString()){const s=clone(source),e=event||{},key=e.eventId;if(typeof key!=="string"||!key.trim()||key.length>120||["__proto__","prototype","constructor"].includes(key))return {state:source,ok:false,message:"A valid unique event ID is required."};if(Object.hasOwn(s.events,key))return {state:source,ok:true,duplicate:true,message:"Duplicate event ignored; original request unchanged."};let r, msg, v;
if(e.type==="request"){v=availability(s,e);if(!v.ok)return {state:source,ok:false,message:v.reason};r={id:"SH-"+String(++s.sequence).padStart(4,"0"),property:e.property,buyer:e.buyer,realtor:e.realtor,date:e.date,time:e.time,status:"pending",followUps:0};s.requests.push(r);msg="Tentative hold created. Awaiting seller approval."}
else{r=s.requests.find(x=>x.id===e.requestId);if(!r)return {state:source,ok:false,message:"Request not found."};
switch(e.type){
case "approve":if(r.status!=="pending")break;r.status="seller_approved";msg="Seller approved. Awaiting realtor confirmation.";break;
case "reject":if(r.status!=="pending")break;r.status="rejected";msg="Seller rejected. Hold released.";break;
case "counter":if(r.status!=="pending")break;v=availability(s,{...r,date:e.date,time:e.time},r.id);if(!v.ok)return {state:source,ok:false,message:v.reason};r.counter={date:e.date,time:e.time};r.status="counter";msg="Seller proposed an alternative; prior hold released.";break;
case "accept_counter":if(r.status!=="counter")break;v=availability(s,{...r,...r.counter},r.id);if(!v.ok)return {state:source,ok:false,message:v.reason};Object.assign(r,r.counter);delete r.counter;r.status="pending";msg="New tentative hold. Seller must approve revised slot.";break;
case "reschedule":if(!["pending","seller_approved","confirmed"].includes(r.status))break;v=availability(s,{...r,date:e.date,time:e.time},r.id);if(!v.ok)return {state:source,ok:false,message:v.reason};r.date=e.date;r.time=e.time;r.status="pending";msg="Rescheduled; approval reset and old slot released.";break;
case "confirm":if(r.status!=="seller_approved")break;v=availability(s,r,r.id);if(!v.ok)return {state:source,ok:false,message:v.reason};r.status="confirmed";msg="Realtor confirmed the fictional showing.";break;
case "follow_up":if(!["pending","counter","seller_approved"].includes(r.status))break;r.followUps++;msg="Simulated follow-up logged. No message sent.";break;
case "cancel":if(!["pending","seller_approved","confirmed","counter"].includes(r.status))break;r.status="cancelled";msg="Cancelled; any hold released.";break;}
if(!msg)return {state:source,ok:false,message:"That action is not permitted in this status."};}
s.events[key]={requestId:r.id,type:e.type};s.history.unshift({at:clock(),requestId:r.id,eventId:key,type:e.type,status:r.status,message:msg});return {state:s,ok:true,message:msg,requestId:r.id};}
return {listings,buyers,realtors,initial,availability,apply};})();

module.exports=AvaEngine;
