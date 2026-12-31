import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const dir=mkdtempSync(join(tmpdir(),'upbit-report-'));
const child=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new','--remote-debugging-pipe','--disable-background-networking','--no-first-run','--no-default-browser-check','--disable-extensions','--user-data-dir='+dir,'about:blank'],
  {stdio:['ignore','ignore','ignore','pipe','pipe']});
let id=0,buffer='',sessionId;
const pending=new Map();
child.stdio[4].setEncoding('utf8');
child.stdio[4].on('data',chunk=>{
 const parts=(buffer+chunk).split('\0');buffer=parts.pop();
 for(const part of parts){
   const r=JSON.parse(part);
   if(pending.has(r.id)){const pair=pending.get(r.id);pending.delete(r.id);
     if(r.error)pair[1](new Error(r.error.message));else pair[0](r.result);
   }
 }
});
function send(method,params={},sess=sessionId){
 return new Promise((resolve,reject)=>{
   const key=++id;pending.set(key,[resolve,reject]);
   child.stdio[3].write(JSON.stringify({id:key,method,params,sessionId:sess})+'\0');
 });
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function ev(expression){
 const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
 if(r.exceptionDetails)throw Error(r.exceptionDetails.exception.description);
 return r.result.value;
}
const timeout=setTimeout(()=>{child.kill();process.exit(2)},30000);
try {
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});
 ({sessionId}=await send('Target.attachToTarget',{targetId,flatten:true}));
 await send('Page.enable');
 await send('Page.navigate',{url:pathToFileURL(resolve(process.argv[2]||'monitor/exports/index.html')).href});
 for(let j=0;j<50;j++){await wait(130); if(await ev('document.querySelector("#mode")?.textContent==="오프라인 스냅샷"'))break;}
 const hasInventory=await ev('!!document.querySelector("#tab-inventory")');
 assert.equal(await ev('document.querySelector("#error").hidden'),true);
 if(process.argv[3]==='intel'){
   await ev('document.querySelector("#tab-intel_watchlist_rank").click()');
   assert.equal(await ev('document.querySelector("#intelTabs").hidden'),false);
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("ACH")'));
   await ev('let rankFilter=document.querySelector(\'select[aria-label="T3 우선 검사"]\'); rankFilter.value="1"; rankFilter.dispatchEvent(new Event("change"))');
   await ev('document.querySelector("#q").value="ACH"; document.querySelector("#q").dispatchEvent(new Event("input"))');
   await wait(400);
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("Alchemy Pay")'));
   await ev('document.querySelector("#tab-snapshot_proposals").click()');
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("Telcoin")'));
   await ev('document.querySelector("#rows tbody tr button").click()');
   assert.ok(await ev('document.querySelector("#detailBody a").href.startsWith("https://snapshot.org/")'));
   await ev('document.querySelector("#close").click()');
   await ev('document.querySelector("#tab-safe_pending").click()');
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("nonce")'));
   for (let tab of ["exchange_diff","intel_signals","intel_coverage"]) {
     await ev('document.querySelector("#tab-'+tab+'").click()');
     assert.ok(await ev('document.querySelector("#error").hidden'));
   }
   await ev('document.querySelector("#tab-intel_watchlist_rank").click()');
   console.log("PASS T4 ranking, priority filter, search, Snapshot reference, Safe, exchange, audit");
 }else if(process.argv[3]==='early'){
   assert.equal(await ev('document.querySelector("#findings").innerText.includes("T3")'),true);
   assert.equal(await ev('document.querySelector("#findings").innerText.includes("Solana ATA")'),true);
   assert.equal(await ev('let t3=document.querySelector(\'select[aria-label="트랙"]\'); t3.value="T3"; t3.dispatchEvent(new Event("change")); t3.value'),"T3");
   await ev('document.querySelector("#tab-ignored").click()');
   assert.equal(await ev('let ata=document.querySelector(\'select[aria-label="유형"]\'); ata.value="Solana ATA"; ata.dispatchEvent(new Event("change")); ata.value'),"Solana ATA");
   await ev('document.querySelector("#q").value="TRUMP"; document.querySelector("#q").dispatchEvent(new Event("input"))');
   await wait(350);
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("TRUMP")'));
   await ev('document.querySelector("#rows tbody tr button").click()');
   assert.ok(await ev('document.querySelector("#detailBody").innerText.includes("feePayer")'));
   await ev('document.querySelector("#close").click()');
   await ev('document.querySelector("#tab-reverse_scan").click()');
   await ev('let nt=document.querySelector(\'select[aria-label="체인"]\'); nt.value="base"; nt.dispatchEvent(new Event("change"))');
   await ev('document.querySelector("#q").value="CLANKER"; document.querySelector("#q").dispatchEvent(new Event("input"))');
   await wait(350);
   assert.equal(await ev('document.querySelectorAll("#rows tbody tr").length'),1);
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("CLANKER")'));
   await ev('document.querySelector("#rows tbody tr button").click()');
   assert.ok(await ev('document.querySelector("#detailBody").innerText.includes("from_block")'));
   await ev('document.querySelector("#close").click()');
   console.log('PASS T3, Solana ATA, search, feePayer details, contract table and block ranges');
 }else{
 assert.equal(await ev('document.querySelectorAll("#rows tbody tr").length'),2);
 assert.ok(await ev('Array.from(document.querySelectorAll("select")).some(x=>x.getAttribute("aria-label")=="Binance Alpha")'));
 await ev('document.querySelector("#tab-watch").click()');
 await ev('document.querySelector("#q").value="STC"; document.querySelector("#q").dispatchEvent(new Event("input"))');
 await wait(350);
 assert.equal(await ev('document.querySelectorAll("#rows tbody tr").length'),1);
 assert.ok(await ev('document.querySelector("#rows").innerText.includes("STC")'));
 await ev('document.querySelector("#tab-ignored").click()');
 await ev('let s=document.querySelector("#filters select"); s.value="bsc"; s.dispatchEvent(new Event("change"))');
 assert.ok(await ev('document.querySelector("#rows").innerText.includes("BNB Smart Chain")'));
 await ev('document.querySelector("#tab-bridges").click()');
 assert.ok(await ev('Array.from(document.querySelectorAll("select")).some(x=>x.getAttribute("aria-label")==="목적지")'));
 await ev('document.querySelector("#tab-paths").click()');
 assert.ok(await ev('document.querySelector("#rows").innerText.length>30'));
 if(hasInventory) {
   await ev('document.querySelector("#tab-inventory").click()');
   await ev('let inv=Array.from(document.querySelectorAll("#filters select")).find(e=>e.getAttribute("aria-label")==="733개 기준"); inv.value="범위 밖"; inv.dispatchEvent(new Event("change"))');
   await ev('document.querySelector("#q").value="0xf43eb8de897fbc7f2502483b2bef7bb9ea179229"; document.querySelector("#q").dispatchEvent(new Event("input"))');
   await wait(600);
   assert.ok(await ev('document.querySelector("#rows").innerText.includes("ZEN")'));
   await ev('document.querySelector("#rows tbody tr button").click()');
   assert.ok(await ev('document.querySelector("#detailBody").innerText.includes("0x41fbba5c")'));
   await ev('document.querySelector("#close").click()');
   console.log("PASS inventory, contract filter, wallet detail");
 }
 }
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await wait(200);
 assert.equal(await ev('document.body.scrollWidth<=window.innerWidth'),true);
 console.log('PASS offline, mobile');
}finally{
 clearTimeout(timeout);
 child.stdio[3].write(JSON.stringify({id:++id,method:'Browser.close'})+'\0');
}
