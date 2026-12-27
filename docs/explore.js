const methods={
  npx:['npx','npx skills add ironlegends/flamegraph-kit -g'],
  codex:['Codex','codex plugin marketplace add ironlegends/flamegraph-kit\ncodex plugin add flamegraph-kit@flamegraph-kit-marketplace'],
  claude:['Claude Code','/plugin install flamegraph-kit --marketplace ironlegends/flamegraph-kit'],
  copilot:['Copilot','copilot plugin install ironlegends/flamegraph-kit'],
  agy:['Antigravity','agy plugin install https://github.com/ironlegends/flamegraph-kit'],
  gemini:['Gemini CLI','gemini extensions install https://github.com/ironlegends/flamegraph-kit'],
  local:['Local files','python install.py --dest "$HOME/.agents/skills"']
}
for(const [key,[label]] of Object.entries(methods))$('#client').add(new Option(label,key))
function showCommand(){
  const [,command]=methods[$('#client').value]
  $('#command').textContent=command
}
$('#client').onchange=()=>{showCommand();enter($('#command'))}
showCommand()
const edges=theme.flatMap(([light,dark])=>[dark,light]).slice(1)
$('.installArt').innerHTML='<svg viewBox="0 0 520 520" fill="none">'+edges.map((stroke,i)=>'<path d="M20 130 260 20 500 130 260 240Z" fill="#361608" fill-opacity=".17" stroke="'+stroke+'" stroke-width="1.5" transform="translate(0 '+(17*(edges.length-1-i))+')"/>').join('')+'</svg>'
let timer
function announce(text){
  $('.status').textContent=text
  clearTimeout(timer)
  timer=setTimeout(()=>{$('.status').textContent=''},3300)
}
document.addEventListener('click',async event=>{
  const button=event.target.closest('[data-copy]')
  if(!button)return
  const el=document.getElementById(button.dataset.copy)
  try{
    await navigator.clipboard.writeText(el.textContent)
    button.innerHTML=icon('check')
    setTimeout(()=>{button.innerHTML=icon('copy')},1450)
    announce(button.dataset.copy==='command'?'Install command copied':'Question copied')
  }catch{
    const range=document.createRange()
    range.selectNodeContents(el)
    const selection=window.getSelection()
    selection.removeAllRanges();selection.addRange(range)
    announce('Text selected. Use your device’s Copy command.')
  }
})
