const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:1400,height:1400}});
p.on('console',m=>console.log('console:',m.text()));p.on('pageerror',e=>console.log('err:',e.message));
for(const k of ['sq','rd']){await p.goto('file://'+path.resolve(__dirname,'table.html')+'?k='+k);
await p.waitForFunction('window.DONE===true',{timeout:60000});await p.screenshot({path:path.resolve(__dirname,'table-'+k+'.png')});}
await b.close();})();
