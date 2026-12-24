// Optional local browser runner. Requires Playwright with Chromium installed.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const source=fs.readFileSync(path.join(__dirname,'../AVA-Showings-v0.2.html'),'utf8');
const spec=fs.readFileSync(path.join(__dirname,'layout.js'),'utf8');
const instrumented=source.replace('</body>',()=>'<script>'+spec+'</script></body>');
if(process.argv[2]==='--emit'){process.stdout.write(instrumented);}
else (async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'ava-layout-'));
  const file=path.join(dir,'test.html');
  let browser;
  try{
    fs.writeFileSync(file,instrumented);
    browser=await require('playwright').chromium.launch({executablePath:process.env.CHROMIUM_PATH});
    for(const [width,height] of [[1280,900],[390,844],[320,740]]){
      const page=await browser.newPage({viewport:{width,height},offline:true});
      await page.goto(pathToFileURL(file).href);
      await page.waitForFunction(()=>/^(PASS|FAIL)/.test(document.title),null,{timeout:10000});
      const result=await page.title(); console.log(result);
      if(!result.startsWith('PASS')) process.exitCode=1;
      await page.close();
    }
  } finally {if(browser) await browser.close();fs.rmSync(dir,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1});
