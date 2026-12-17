const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{
const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
try{
const p=await b.newPage({viewport:{width:1160,height:790},deviceScaleFactor:1.4});
p.on('dialog',d=>d.accept());p.setDefaultTimeout(4500);
await p.route('https://**',r=>{let u=r.request().url(),path=u.includes('tailwind')?'tail.js':u.includes('all.min')?'all.css':u.includes('solid-900.woff2')?'fa-solid-900.woff2':null;return path?r.fulfill({path,headers:{'Access-Control-Allow-Origin':'*'}}):r.abort()});
const go=s=>p.goto('http://127.0.0.1:5217'+s),snap=async(n,fullPage=false)=>{await p.waitForTimeout(250);await p.screenshot({path:n+'.png',fullPage});console.log(n,(await p.innerText('body')).slice(0,135))},click=async s=>{await p.locator(s).first().click();await p.waitForLoadState()},login=async pass=>{await p.fill('#username','admin');await p.fill('#password',pass);await click('form button')};
await go('/login');await snap('login');await go('/dashboard');await snap('deny');await login('uji');await snap('bad');await login('admin123');await snap('dash',true);await click('form[action*="ranking"] button');await snap('empty');await go('/');await snap('portal',true);
for(let i=0;i<=15;i++){
await go('/');let num=('0'+i).slice(-2);
await p.fill('#full_name','Kandidat '+num);await p.fill('#contact','uji'+num+'@example.org');await p.setInputFiles('#cv_file',!i?'format.txt':i===2?'CV02.docx':'CV'+num+'.pdf');
if(i===1||i===2)await snap('form'+i,true);
await click('form button');await p.waitForSelector('#full_name');if(i<3)await snap('res'+i);
}
await go('/dashboard');await snap('full',true);await click('form[action*="ranking"] button');await snap('rank');await snap('after',true);
let url=await p.locator('a[href*="uploads"]').first().getAttribute('href');let resp=await p.request.get('http://127.0.0.1:5217'+url);console.log('PDF',resp.status(),(await resp.body()).equals(fs.readFileSync('CV01.pdf')));
await click('button[value=close]');await snap('closed');await go('/');await snap('stop',true);await go('/dashboard');await click('button[value=open]');await snap('open');await p.fill('#deadline','2026-12-01T10:00');await click('form:has(#deadline) button');await snap('expired');await go('/');await snap('late',true);await go('/dashboard');await p.fill('#deadline','2026-12-31T23:59');await click('form:has(#deadline) button');await click('a[href="/logout"]');await snap('logout');await go('/dashboard');await snap('again');
}finally{await b.close()}
})()

