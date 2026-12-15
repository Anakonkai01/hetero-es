const {chromium}=require(process.env.P+'/heteroes/node_modules/playwright')
const fs=require('fs'),path=require('path')
const scenes=JSON.parse(fs.readFileSync('work/scenes.json'))
;(async()=>{
let b=await chromium.launch({args:['--disable-gpu','--allow-file-access-from-files']})
try{
let p=await b.newPage({viewport:{width:1920,height:1080}})
fs.writeFileSync('work/demo.html','<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;padding:52px 78px;color:#102c43;background:#f5f8fa;font:35px Lato,sans-serif}header{display:flex;align-items:center;gap:32px;font-size:31px;font-weight:900}header i{margin-left:auto;font:700 24px Lato;color:#10786e}header span{padding:9px 20px;background:#0b766e;color:white;border-radius:10px}h1{margin:27px 0 32px;font-size:64px;letter-spacing:-1px}main{height:620px;border-radius:21px;overflow:hidden;background:#fff;border:2px solid #cedfe2;display:flex;align-items:center;justify-content:center;gap:25px;position:relative;padding:32px}footer{margin-top:25px;line-height:1.35;font-size:37px;width:95%;font-weight:700}#track{position:absolute;bottom:0;left:0;background:#098776;height:13px}.tile{width:31%;height:390px;border-radius:16px;padding:42px 15px;display:flex;justify-content:center;align-items:center;flex-direction:column;gap:30px;color:#183a51;background:#eef4f6;text-align:center}.on{background:#0f716c;color:white}.tile strong{font-size:76px}.bar{display:flex;align-items:center;gap:35px;margin:30px 0;font-weight:700}.bar span{width:260px;text-align:right}.bar i{display:block;background:#0b827a;height:62px;border-radius:7px}.code{width:100%;padding:14px 20px}.code b{font:700 29px monospace;color:#65e6ca;display:block;margin-bottom:21px}.code div{font:30px/1.4 monospace;white-space:pre-wrap;overflow-wrap:anywhere;color:white;padding:3px 11px;border-left:6px solid transparent}.code .lit{border-left-color:#efbb69;background:#1c485a;color:#ffe2a4}img{position:absolute}main>i{position:absolute;border:6px solid #e3971c;border-radius:12px;box-shadow:0 0 0 3000px #16324823}</style><header><span>HeteroES</span><b></b><i></i></header><h1></h1><main></main><footer></footer><div id=track></div>')
await p.goto('file://'+path.resolve('work/demo.html'))
let t=0,concat='ffconcat version 1.0\n',meta=';FFMETADATA1\ntitle=HeteroES • Countdown\n',fn
for(let [n,s] of scenes.entries()){
 let [d,title,caption,content,tag]=s
 meta+='[CHAPTER]\nTIMEBASE=1/1000\nSTART='+t*1000+'\nEND='+(t+d)*1000+'\ntitle='+title+'\n'
 const count=await p.evaluate(async ({n,s})=>{
  let [d,title,caption,[k,x,y],tag]=s
  const $=v=>document.querySelector(v),m=$('main')
  m.innerHTML='';m.style.background=k=='C'?'#10283b':'white'
  $('h1').textContent=title;$('footer').textContent=caption;$('header b').textContent=String(n+1).padStart(2,'0')+'  /  17';$('header i').textContent=tag
  let count=14
  if(k=='D'){
   m.innerHTML=x.map(([a,b])=>'<div class=tile><strong>'+a+'</strong>'+b+'</div>').join('')
   window.tick=q=>m.querySelectorAll('.tile').forEach((a,i)=>a.classList.toggle('on',Math.min(2,Math.floor(q*3))===i));count=3
  }else if(k=='B'){
   let max=Math.max(...x.map(r=>+r[1]))
   m.innerHTML='<div style="width:95%">'+x.map(([a,b])=>'<div class=bar><span>'+a+'</span><i></i><b>'+b+'</b></div>').join('')+'</div>'
   window.tick=q=>m.querySelectorAll('i').forEach((a,i)=>a.style.width=1080*x[i][1]/max*(1-Math.pow(1-Math.min(1,q*1.35),3))+'px')
  }else if(k=='C'){
   m.innerHTML='<div class=code><b>'+x+'</b></div>'
   const c=$('.code')
   for(let l of y.trimEnd().split('\n')){let row=document.createElement('div');row.textContent=l;c.appendChild(row)}
   for(let size=30;c.offsetHeight>586&&size>=21;size--)c.querySelectorAll('div').forEach(e=>e.style.fontSize=size+'px')
   count=c.querySelectorAll('div').length
   window.tick=q=>c.querySelectorAll('div').forEach((a,i)=>a.classList.toggle('lit',Math.round((count-1)*q)===i))
  }else{
   m.innerHTML='<img><i></i>';let im=$('img');im.src=x;await im.decode()
   let [left,top,w,h]=y
   window.tick=q=>{
    let sc=Math.min(2.15,Math.min(1650/w,531/h))*(.88+.12*(1-(1-q)**3))
    sc=Math.max(1.23,sc)
    const l=Math.min(0,Math.max(1760-1440*sc,880-(left+w/2)*sc)),u=Math.min(0,Math.max(617-im.naturalHeight*sc,306-(top+h/2)*sc))
    Object.assign(im.style,{left:l+'px',top:u+'px',width:1440*sc+'px'})
    Object.assign($('main>i').style,{left:l+left*sc+'px',top:u+top*sc+'px',width:w*sc+'px',height:h*sc+'px'})
   }
  }
  if(m.scrollHeight>m.clientHeight+5&&k!='W'||$('footer').getBoundingClientRect().bottom>1065)throw Error('overflow '+n)
  return count
 },{n,s})
 let start=0
 for(let i=0;i<count;i++){
  let end=content[0]=='W'||content[0]=='B'?(i===count-1?d*24:(i+1)*3):Math.round((i+1)*d*24/count)
  await p.evaluate(([q,prog])=>{tick(q);document.querySelector('#track').style.width=prog+'%'},[i/(count-1),(t+end/24)/1.55])
  fn='clip-'+n+'-'+i+'.jpg'
  await p.screenshot({path:'work/'+fn,quality:94})
  concat+="file '"+fn+"'\noption framerate 24\nduration "+((end-start)/24).toFixed(8)+"\n"
  start=end
 }
 t+=d
}
fs.writeFileSync('work/video.concat',concat+"file '"+fn+"'\noption framerate 24\n")
fs.writeFileSync('work/demo.meta',meta)
}finally{await b.close()}
})()
