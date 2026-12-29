export const hub='http://127.0.0.1:8791/?hub36'
const desk='http://127.0.0.1:8778/'
export const routes:Record<string,string>={
 desk,shadow:desk+'?view=shadow',league:desk+'?view=league',portfolio:desk+'?view=portfolio',
 research:desk+'?view=research',settings:desk+'?view=settings',15:desk+'#phase15',
 ...Object.fromEntries([...Array.from({length:15},(_,i)=>16+i),35].map(n=>[n,'http://127.0.0.1:'+(8763+n)+'/'])),
 31:'http://127.0.0.1:8791/?swing31',32:'http://127.0.0.1:8791/?day32',
 98:'http://127.0.0.1:8799/',
 97:'http://127.0.0.1:8798/?phase97',
 96:'http://127.0.0.1:8798/?phase96',
 95:'http://127.0.0.1:8798/?phase95',
 94:'http://127.0.0.1:8798/?phase94',
 93:'http://127.0.0.1:8798/?phase93',
 92:'http://127.0.0.1:8798/?phase92',
 91:'http://127.0.0.1:8798/?phase91',
 90:'http://127.0.0.1:8798/?phase90',
 89:'http://127.0.0.1:8798/?phase89',
 88:'http://127.0.0.1:8798/?phase88',
 87:'http://127.0.0.1:8798/?phase87',
 86:'http://127.0.0.1:8798/?phase86',
 85:'http://127.0.0.1:8798/?phase85',
 84:'http://127.0.0.1:8798/?phase84',
 83:'http://127.0.0.1:8798/?phase83',
 82:'http://127.0.0.1:8798/?phase82',
 81:'http://127.0.0.1:8798/?phase81',
 80:'http://127.0.0.1:8798/?phase80',
 79:'http://127.0.0.1:8798/?phase79',
 78:'http://127.0.0.1:8798/?phase78',
 77:'http://127.0.0.1:8798/?phase77',
 76:'http://127.0.0.1:8798/?phase76',
 75:'http://127.0.0.1:8798/?phase75',
 74:'http://127.0.0.1:8798/?phase74',
 73:'http://127.0.0.1:8798/?phase73',
 72:'http://127.0.0.1:8798/?phase72',
 71:'http://127.0.0.1:8798/?phase71',
 70:'http://127.0.0.1:8798/?phase70',
 69:'http://127.0.0.1:8798/?phase69',
 68:'http://127.0.0.1:8798/?phase68',
 67:'http://127.0.0.1:8798/?phase67',
 66:'http://127.0.0.1:8791/?phase66',
 65:'http://127.0.0.1:8791/?phase65',
 64:'http://127.0.0.1:8791/?phase64',
 63:'http://127.0.0.1:8791/?phase63',
 62:'http://127.0.0.1:8791/?phase62',
 60:'http://127.0.0.1:8791/?phase60',
 59:'http://127.0.0.1:8791/?phase59',
 58:'http://127.0.0.1:8791/?phase58',
 57:'http://127.0.0.1:8791/?phase57',
 56:'http://127.0.0.1:8791/?phase56',
 55:'http://127.0.0.1:8791/?phase55',
 54:'http://127.0.0.1:8791/?phase54',
 53:'http://127.0.0.1:8791/?phase53',
 52:'http://127.0.0.1:8791/?phase52',
 51:'http://127.0.0.1:8791/?phase51',
 50:'http://127.0.0.1:8791/?phase50',
 49:'http://127.0.0.1:8791/?phase49',
 48:'http://127.0.0.1:8791/?phase48',
 47:'http://127.0.0.1:8791/?phase47',
 46:'http://127.0.0.1:8791/?phase46',
 45:'http://127.0.0.1:8791/?intel45',
 44:'http://127.0.0.1:8791/?audit44',
 43:'http://127.0.0.1:8791/?regimes43',
 42:'http://127.0.0.1:8791/?validation42',
 41:'http://127.0.0.1:8791/?rotation41',
 40:'http://127.0.0.1:8791/?exits40',
 39:'http://127.0.0.1:8791/?allocation39',
 38:'http://127.0.0.1:8791/?arena38',
 37:'http://127.0.0.1:8791/?forward37',
 33:'http://127.0.0.1:8791/?scalp33',34:'http://127.0.0.1:8791/?news34'
}
export function destination(key:string,language:string){
 const link=routes[key]
 if(link?.startsWith(desk)){
  const u=new URL(link)
  u.searchParams.set('lang',language)
  return u.href
 }
 return hub+'#'+key
}

// Only relay known local destinations to the parent. Leave external references alone.
export function bridge(){
 if(window.parent===window)return
 document.addEventListener('click',e=>{
  if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey)return
  const a=e.target instanceof Element?e.target.closest('a'):null
  if(!a)return
  const found=Object.entries(routes).find(([,url])=>url===a.href)
  if(!found)return
  e.preventDefault()
  window.parent.postMessage({paperNavigation:found[0]},new URL(hub).origin)
 })
}
