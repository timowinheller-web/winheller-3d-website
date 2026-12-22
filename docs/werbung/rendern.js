const {chromium}=require('playwright'),path=require('path');
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+path.join(__dirname,'vorlage.html'));await p.evaluate(()=>document.fonts.ready);
for(const e of await p.$$('.ad'))await e.screenshot({path:path.join(__dirname,await e.getAttribute('id')+'.jpg'),type:'jpeg',quality:93});
await b.close()})();
