const fs=require('node:fs');
process.chdir(__dirname);
const read=name=>fs.readFileSync(name,'utf8');
const engine=read('standalone/engine.js').replace('module.exports=AvaEngine;','');
// Keep the v0.1 files untouched. Support older Chromium in the embedded copy.
const original=read('standalone/AVA-Showings.html')
  .replace('Object.hasOwn(s.events,key)','Object.prototype.hasOwnProperty.call(s.events,key)')
  .replace('replaceAll("_"," ")','split("_").join(" ")')
  .replace('maximumFractionDigits:0','minimumFractionDigits:0,maximumFractionDigits:0')
  .replace('</style>','body{overflow-wrap:anywhere}.grid>section{min-width:0}@media(max-width:760px){.grid{grid-template-columns:minmax(0,1fr)}} </style>');
const ui=read('src/ui.js').replace('/*STANDALONE*/',()=>JSON.stringify(original).replace(/</g,'\\u003c'));
let html=read('src/shell.html');
for(const [key,source] of Object.entries({ENGINE:engine,CONTRACT:read('src/contract.js'),DESK:read('src/desk.js'),UI:ui}))
  html=html.replace('/*'+key+'*/',()=>source);
fs.writeFileSync('AVA-Showings-v0.2.html',html);
