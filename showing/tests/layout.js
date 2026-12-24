// Run only against a throwaway copy of the combined page in a fresh browser profile.
(async function(){
 const get=s=>document.querySelector(s);
 const assert=(x,label)=>{if(!x) throw Error(label)};
 const settle=async fn=>{for(let i=0;i<600;i++) {if(fn()) return; await new Promise(r=>setTimeout(r,8));}
   throw Error('timeout '+fn+' '+get('#note').textContent)};
 const click=s=>{assert(get(s),'missing '+s);get(s).click()};
 const op=k=>click('[data-op="'+k+'"]');
 const has=s=>get('#queue').innerText.includes(s);
 const checks=[];
 function layout(d,grid,label,bp) {
   const root=d.documentElement,w=root.clientWidth, g=d.querySelector(grid);
   const a=g.children[0].getBoundingClientRect(), b=g.children[1].getBoundingClientRect();
   assert(w>0 && a.width>0 && b.width>0,label+' hidden');
   assert(root.scrollWidth<=w,label+' overflow '+root.scrollWidth+' vs '+w);
   const stacked=w<=bp;
   assert(stacked?b.top>=a.bottom-1:b.left>=a.right-1,label+' columns');
   let controls=0;
   for(const el of d.querySelectorAll('input,select,button,summary')) {
     const r=el.getBoundingClientRect();if(!r.width || !r.height) continue;
     assert(r.left>=-1 && r.right<=w+1,label+' clipped '+el.outerHTML.slice(0,60));
     controls++;
   }
   document.title="testing "+label; checks.push(label+' '+w+'px/'+(stacked?1:2)+'col/'+controls+' controls');
 }
 try{
   layout(document,'.layout','empty',780);
   click('#intake button');await settle(()=>has('Revision 1'));
   op('crm');await settle(()=>has('Acknowledged only'));
   assert(!get('[data-op=confirm]'),'CRM enabled confirm');
   op('approve');await settle(()=>get('[data-op=calendar]'));
   layout(document,'.layout','approved',780);
   op('calendar');await settle(()=>!get('[data-op=calendar]'));op('listing');await settle(()=>get('[data-op=confirm]'));
   get('#slot').value='15:30';op('counter');await settle(()=>has('Revision 2'));
   assert(!get('[data-op=confirm]') && !has('Acknowledged only'),'counter retained checks');
   get('#slot').value='16:00';op('reschedule');await settle(()=>has('Revision 3'));
   op('approve');await settle(()=>get('[data-op=calendar]'));
   op('listing');await settle(()=>!get('[data-op=listing]'));op('calendar');await settle(()=>get('[data-op=confirm]'));
   layout(document,'.layout','ready',780);
   op('confirm');await settle(()=>has('Simulated confirmation'));op('cancel');await settle(()=>has('cancelled'));
   click('#retry');await settle(()=>get('#note').innerText.includes('Duplicate'));
   assert(has('cancelled') && document.querySelectorAll('article').length===1,'replay revived request');
   click('#intake button');await settle(()=>document.querySelectorAll('article').length===2);
   op('reject');await settle(()=>has('declined'));
   assert(!get('[data-op]'),'terminal action exposed');
   click('#soloTab'); const frame=get('#solo');
   await settle(()=>frame.contentDocument && frame.contentDocument.querySelector('#newRequest'));
   const d=frame.contentDocument;
   d.querySelector('#newRequest button[type=submit]').click();
   assert(d.querySelector('[data-act=approve]'),'standalone intake '+d.querySelector('#notice').innerText);
   layout(d,'.grid','standalone',760);
   d.querySelector('[data-act=approve]').click();d.querySelector('[data-act=confirm]').click();
   assert(d.querySelector('.status.confirmed'),'standalone confirm');
   d.querySelector('[data-act=cancel]').click();assert(d.querySelector('.status.cancelled'),'standalone cancel');
   click('#coreTab');assert(has('cancelled') && has('declined') && document.querySelectorAll('article').length===2,'mode isolation');
   document.title='PASS '+innerWidth+'x'+innerHeight+' '+checks.join(', ')+' | both flows and replay';
 }catch(e){document.title='FAIL '+e.message+' after '+checks.join(', ');}
})();
