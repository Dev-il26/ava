// Reuse v0.2's shell and standalone tab. Never bundle the mock transport in the connected app.
const fs=require('node:fs');
process.chdir(__dirname);
const read=p=>fs.readFileSync(p,'utf8');
const original=read('../standalone/AVA-Showings.html');
const shell=read('../src/shell.html')
  .replace("connect-src 'none'", "connect-src 'self'")
  .replace('Showing Desk 0.2','Showing Desk 0.3')
  .replace('Core mock','Core lab').replace('Offline · Fictional only','Local · Fictional only')
  .replace('<div id="queue"></div>', '<div id="queue"></div><details><summary>Find by appointment ID</summary><form id="lookupForm"><label>Core appointment UUID<input id="lookupId" required maxlength="36" autocomplete="off"></label><button>Read appointment</button></form></details>')
  .replace('Reset mock','Reload queue').replace('Create mock request','Create lab request')
  .replace('Core v0.1','Core v0.2')
  .replace('No calls, messages or calendar writes. Reload clears this mock.','Reading Core…')
  .replace('To revise an open request, change the date or time here and use its counteroffer or reschedule button.',
    'Counteroffer uses only the date and time. Replace details uses all five fields and clears other slot choices.')
  .replace(/<details class="panel">.*<\/details>/,
    '<div id="selected" class="panel"><p>Select a request to review its current approval.</p></div>')
  .replace(/<footer>.*<\/footer>/,'<footer>AVA v0.3 · Local PostgreSQL lab · All showings unverified. No real bookings or messages.</footer>')
  .replace('</style>', '.item{width:100%;text-align:left;white-space:normal;overflow-wrap:anywhere}.item[aria-pressed=true]{background:#e3f3e7;border-color:#216351}#selected{margin-top:14px}#queue{gap:6px;max-height:310px;overflow:auto}.item small{display:block}.ui-error{color:#953e24}button{overflow-wrap:anywhere}</style>');
const ui=read('ui.js').replace('/*STANDALONE*/',()=>JSON.stringify(original).replace(/</g,'\\u003c'));
const code=read('../standalone/engine.js').split('const travel=')[0].replace('const AvaEngine=(()=>{','');
if(!code.includes('const buyers=') || code.includes('function apply')) throw Error('Fixture definitions changed');
fs.writeFileSync('desk.html',shell.replace(/\/\*ENGINE\*\/[\s\S]*?\/\*UI\*\//,()=>code+ui));
