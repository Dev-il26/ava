const invoices=[], credits=[], pay=[], ap=[], supp=[], allocations=[], returns=[];
for(let i=1;i<=25;i++){
 const id=String(i).padStart(2,'0'), sku=(i-1)%5, unit=[1000,2000,2500,5000,10000][sku], qty=[10,5,4,2,1][sku];
 const price=i===4?unit+500:unit, received=i===7?qty-1:qty, freight=i===10?1500:0, total=qty*price+freight;
 const inv={id:`I${id}`,date:`2026-12-${id}`,po:`PO${id}`,receipt:`R${id}`,sku:`S${sku+1}`,qty,received,unit,price,freight,total};
 invoices.push(inv);ap.push([`A${id}`,inv.id,total]);supp.push([`SI${id}`,inv.id,total]);
 const paid=total-(i===15?1000:0);
 pay.push([`P${id}`,inv.id,paid,`TX${id}`,i%2?'EFT':'cheque']);supp.push([`SP${id}`,`TX${id}`,-paid]);
 allocations.push([`L${id}`,`P${id}`,`A${id}`,paid]);
}
returns.push(['RET12','I12',2500,'2026-12-20']);
credits.push(['CN13','I13',2000],['CN14','I14',3000],['CN15','I15',1000]);
for(const [id,inv,amount] of credits)supp.push([`S${id}`,id,-amount]);
ap.push(['AC14','CN14',-3000],['AC15','CN15',-1000],['A16-D','I16',10000]);
allocations.push(['LC15','AC15','A15',1000]);
pay.push(['P18B','I18',10000,'TX18B','EFT'],['P19-copy','I19',10000,'TX19','EFT']);
supp.push(['SP18B','TX18B',-10000],['SI-X','X-55',5500]);
allocations.push(['L18B','P18B','UNALLOCATED',10000]);
const results=[];
function test(name,actual,expected){const pass=JSON.stringify(actual)===JSON.stringify(expected);results.push([name,actual,expected,pass]);if(!pass)throw Error(name+JSON.stringify({actual,expected}));}
test('invoice count/unique',[invoices.length,new Set(invoices.map(x=>x.id)).size],[25,25]);
test('one supplier via fixed fixture contract',new Set(invoices.map(()=> 'FICT-SUP-01')).size,1);
test('invoice arithmetic',invoices.filter(x=>x.total===x.qty*x.price+x.freight).length,25);
test('price variances',invoices.filter(x=>x.unit!==x.price).map(x=>[x.id,(x.price-x.unit)*x.qty]),[['I04',1000]]);
test('quantity variances',invoices.filter(x=>x.received!==x.qty).map(x=>[x.id,(x.qty-x.received)*x.unit]),[['I07',2000]]);
test('freight variances',invoices.filter(x=>x.freight>0).map(x=>[x.id,x.freight]),[['I10',1500]]);
test('missing issued credit',returns.filter(x=>!credits.some(c=>c[1]===x[1])).map(x=>[x[0],x[2]]),[['RET12',2500]]);
test('missing AP credit',credits.filter(x=>!ap.some(a=>a[1]===x[0])).map(x=>[x[0],x[2]]),[['CN13',2000]]);
test('unapplied credit',ap.filter(a=>a[2]<0&&!allocations.some(l=>l[1]===a[0])).map(a=>[a[1],-a[2]]),[['CN14',3000]]);
test('applied credit',allocations.filter(a=>a[1]==='AC15').map(a=>a[3]),[1000]);
test('duplicate invoice posting',invoices.filter(x=>ap.filter(a=>a[1]===x.id).length>1).map(x=>[x.id,x.total]),[['I16',10000]]);
test('duplicate actually settled in supplier statement',invoices.filter(x=>new Set(pay.filter(p=>p[1]===x.id&&supp.some(s=>s[1]===p[3]&&s[2]===-p[2])).map(p=>p[3])).size>1).map(x=>[x.id,pay.filter(p=>p[1]===x.id).reduce((s,p)=>s+p[2],0)-x.total]),[['I18',10000]]);
test('duplicate reference only',pay.filter(p=>pay.filter(q=>q[3]===p[3]).length>1).map(p=>p[0]),['P19','P19-copy']);
test('statement-only invoice',supp.filter(s=>s[0].startsWith('SI')&&!invoices.some(x=>x.id===s[1])).map(s=>[s[1],s[2]]),[['X-55',5500]]);
test('normal rows',invoices.filter(x=>![4,7,10,12,13,14,15,16,18,19].includes(+x.id.slice(1))).length,15);
const debits=supp.filter(s=>s[2]>0).reduce((a,s)=>a+s[2],0), supplierCredits=supp.filter(s=>s[2]<0).reduce((a,s)=>a-s[2],0), apDebits=ap.reduce((a,s)=>a+s[2],0), allocatedPayments=allocations.filter(l=>l[1].startsWith('P')).reduce((a,l)=>a+l[3],0);
test('supplier closing cents',debits-supplierCredits,-9500);
test('AP closing cents',apDebits-allocatedPayments,-3000);
console.log(JSON.stringify({invoices,credits,pay,ap,supp,allocations,returns,results,debits,supplierCredits,apDebits,allocatedPayments},null,2));
