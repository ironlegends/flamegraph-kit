const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s))
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>'
const reduce=matchMedia('(prefers-reduced-motion: reduce)')
const ease=[.21,.78,.23,1]
const motions=new Map()
function enter(el,delay=0,offset=8){
  motions.get(el)?.cancel()
  if(reduce.matches)return
  const animation=Motion.animate(el,{opacity:[.15,1],transform:['translateY('+offset+'px)','translateY(0px)']},{duration:.43,delay,ease})
  motions.set(el,animation)
}
const {cases}=evidence
const seconds=n=>n.toFixed(3)+' s'
const stories={
  events:['For 1,024 events, the counter made 4,096 reads. It went through the whole list again for each category.','One trip through the list was enough. All four totals stayed the same.'],
  'io-large':['The program made a separate write for each of 4,096 records.','Saving 128 records at a time took just 32 writes. The file was identical. It used more memory but stayed within the limit.'],
  batch:['The program searched the same list 256 times. Each search started at the beginning.','An index sped up the searches but used too much memory. With this memory limit, keep the original version.']
}
let current,barMotion
function showCase(key,initial=false){
  if(current===key)return
  current=key
  for(const b of $$('[data-case]'))b.setAttribute('aria-pressed',String(b.dataset.case===key))
  const {before,after,saved}=cases[key]
  const [beforeText,afterText]=stories[key]
  $('#story').innerHTML='<h3>'+saved.toFixed(2)+' s saved</h3><p>'+beforeText+'</p><p>'+afterText+'</p>'
  $('#beforeTime').textContent=seconds(before)
  $('#afterTime').textContent=seconds(after)
  const value=after/before
  barMotion?.stop()
  if(reduce.matches||initial)$('#afterBar').style.transform='scaleX('+value+')'
  else{
    const from=$('#afterBar').getBoundingClientRect().width/$('#beforeBar').getBoundingClientRect().width
    barMotion=Motion.animate(from,value,{duration:.56,ease,onUpdate:n=>$('#afterBar').style.transform='scaleX('+n+')'})
    enter($('#story'));enter($('#afterTime'),0,4);enter($('#beforeTime'),0,4)
  }
}
for(const b of $$('[data-case]'))b.onclick=()=>showCase(b.dataset.case)
showCase('batch',true)
if(!reduce.matches){
  enter($('.intro'),0,13)
  enter($('#finding'),.14,12)

  const reveal=new IntersectionObserver(entries=>{
    for(const entry of entries)if(entry.isIntersecting){
      reveal.unobserve(entry.target)
      enter(entry.target,0,13)
    }
  },{threshold:.12})
  for(const part of $$('.timings,#story,.setup,.installArt'))reveal.observe(part)
}
reduce.addEventListener('change',()=>{
  if(reduce.matches){
    for(const control of motions.values())control.cancel()
    barMotion?.stop()
    const trial=cases[current]
    $('#afterBar').style.transform='scaleX('+trial.after/trial.before+')'
  }
})
