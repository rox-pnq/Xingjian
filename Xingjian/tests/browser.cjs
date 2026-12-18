/* Requires Playwright and local Chrome. Starts a disposable, private test vault. */
const {chromium}=require('playwright');
const {spawn,spawnSync}=require('child_process'),path=require('path'),fs=require('fs'),os=require('os');
const {pathToFileURL}=require('url'),assert=require('node:assert/strict');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'xingjian-ui-'));
const py=process.env.XJ_PYTHON||'python';
const prefix=['-I','-B',path.resolve(__dirname,'../plugins/xingjian/xingjian.py'),'--vault',tmp];
const cli=(...args)=>spawnSync(py,[...prefix,...args],{encoding:'utf8'});
(async()=>{
const archive=path.join(tmp,'demo.json');
fs.writeFileSync(archive,JSON.stringify({format:'LLM_CONTEXT_ARCHIVE',version:'1.0',archive_date:'2026-12-01',
 projects:{isle:{name:'浮岛',status:'暂停',progress:'十张'},lake:{name:'湖面',status:'已完成'}},user_profile:{preferred_language:'中文'},
 conversation_history_compressed:[{topic:'渲染',summary:'渲染湖面完成'}]}));
assert.equal(cli('import',archive).status,0);
let browser,child;
try{
 browser=await chromium.launch({channel:process.env.XJ_BROWSER||'chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1366,height:820},acceptDownloads:true});
 page.setDefaultTimeout(6000);
 page.on('pageerror',e=>console.error(e.message));
 const errors=[],remote=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('http://127.0.0.1:'))remote.push(r.url())});
 const $=q=>page.locator(q),btn=(s,part='#modalBody')=>$(part).getByRole('button',{name:s,exact:true});
 const snap=pathToFileURL(path.join(tmp,'星笺.html')).href;
 await page.goto(snap);
 assert.equal(await $('#add').isVisible(),false);
 await page.waitForFunction(()=>typeof screen!=='undefined'&&document.querySelector('#stats').textContent.includes('4 条'));
 await $('#plus').click();assert.equal(await $('#zoom').innerText(),'120%');
 await $('#reset').click();assert.equal(await $('#zoom').innerText(),'100%');
 await page.waitForFunction(()=>!pending&&centers[0]?.scale===1);
 const hub=await page.evaluate(()=>{let a=centers.find(x=>x.c.title==='浮岛'),bb=canvas.getBoundingClientRect();return {x:a.sx+bb.left,y:a.sy+bb.top}});
 await page.mouse.click(hub.x,hub.y);assert.equal(await $('#detail h2').innerText(),'浮岛');
 await page.mouse.move(310,390);await page.mouse.down();await page.mouse.move(415,420,{steps:4});await page.mouse.up();
 assert(await page.evaluate(()=>Math.abs(yaw)>.2));await $('#reset').click();
 await $('[data-tab=list]').click();assert.equal(await $('.card').count(),4);
 await page.keyboard.press('/');await page.keyboard.type('ZZZZ');assert(await $('#empty').isVisible());
 await $('#resetFilter').click();await $('#filters').click();await $('#status').selectOption('暂停');assert.equal(await $('.card').count(),1);
 await $('#clear').click();await $('[data-tab=time]').click();assert.equal(await $('.day').count(),1);
 await page.setViewportSize({width:390,height:844});await $('.card').first().click();assert(await $('aside').isVisible());
 await $('.mobile').click();assert(!await $('aside').isVisible());
 await $('[data-tab=map]').click();assert(await $('#sky').isVisible());
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
 await page.setViewportSize({width:1366,height:820});
 child=spawn(py,[...prefix,'edit','--no-open'],{stdio:['ignore','pipe','pipe']});
 const link=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('editor timeout')),6000);
  let s='';child.stdout.on('data',chunk=>{s+=chunk.toString();const m=s.match(/http:\/\/127\.0\.0\.1:\d+\/#[\w-]+/);if(m){clearTimeout(timer);resolve(m[0])}});
 });
 await page.goto(link);await page.waitForFunction(()=>document.querySelector('#stats').textContent.includes('4 条'));
 await $('#add').click();await $('input[name=title]').fill('新增一条');await $('textarea').fill('测试原文 </script><script>throw Error("bad")</script>');
 await btn('保存记忆').click();await $('#modal').waitFor({state:'hidden'});
 assert.equal(await $('#detail h2').innerText(),'新增一条');
 await btn('编辑','aside').click();await $('textarea').fill('修改后');await btn('保存记忆').click();
 await page.waitForFunction(()=>document.querySelector('#detail .body').innerText==='修改后');
 await btn('版本','aside').click();await $('#modalBody .related').last().click();await btn('恢复此版本').click();
 await page.waitForFunction(()=>document.querySelector('.counter').innerText==='v3');
 assert((await $('#detail .body').innerText()).includes('测试原文'));
 await btn('归档','aside').click();await btn('归档').click();await $('#modal').waitFor({state:'hidden'});
 await $('#filters').click();await $('#archived').check();await $('#filters').click();
 assert.equal(await $('#detail h2').innerText(),'新增一条');await btn('取消归档','aside').click();await btn('取消归档').click();
 await page.waitForFunction(()=>document.querySelector('.counter').innerText==='v5');
 await $('#help').click();
 const packet=page.waitForEvent('download');await btn('交接 JSON').click();
 const handoff=await packet;
 const entries=JSON.parse(fs.readFileSync(await handoff.path(),'utf8')).memory_cards;
 assert.equal(entries.length,5);assert(!('version' in entries[0]));
 assert.equal(JSON.parse(cli('import',await handoff.path(),'--preview').stdout).skipped,5);
 const download=page.waitForEvent('download');await btn('完整备份').click();
 const file=await download;assert.equal(JSON.parse(fs.readFileSync(await file.path(),'utf8')).entries.length,9);
 await btn('结束编辑').click();await page.waitForFunction(()=>document.querySelector('#modalTitle').innerText==='编辑器已关闭');
 await page.goto(snap);await $('#search').fill('测试原文');assert.equal(await $('#detail h2').innerText(),'新增一条');
 assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
 console.log('PASS · desktop, mobile, rotate, zoom, select, search, filter, timeline, create, edit, history, archive, backup, offline refresh, no outbound requests');
}finally{
 if(browser)await browser.close();
 if(child&&child.exitCode===null)child.kill();
 if(path.dirname(tmp)===path.resolve(os.tmpdir())&&path.basename(tmp).startsWith('xingjian-ui-'))fs.rmSync(tmp,{recursive:true,force:true,maxRetries:3});
}
})().catch(e=>{console.error(e.stack);process.exitCode=1})
