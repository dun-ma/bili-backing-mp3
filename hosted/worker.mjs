const headers={'Referer':'https://www.bilibili.com/','User-Agent':'Mozilla/5.0'};
async function getData(endpoint,params){
  const r=await fetch('https://api.bilibili.com'+endpoint+'?'+new URLSearchParams(params),{headers,redirect:'manual'});
  if(!r.ok) throw Error('B 站暂时无法访问该视频（'+r.status+'），请稍后再试。');
  const j=await r.json();
  if(j.code!==0 || !j.data) throw Error('无法获取此公开视频：'+(j.message||'请检查链接'));
  return j.data;
}
async function audio(text){
  const match=text.replaceAll('\\:',':').match(/https?:\/\/[^\s【】。，、！？<>"']+/i);
  if(!match) throw Error('请粘贴包含网址的 B 站分享文本。');
  let url=new URL(match[0]);
  if(url.hostname==='b23.tv' && /^\/[a-z\d]+\/?$/i.test(url.pathname)){
    const redirect=await fetch('https://b23.tv'+url.pathname,{headers,redirect:'manual'});
    if(!redirect.headers.has('location')) throw Error('短链无法打开，请试试视频页的完整链接。');
    url=new URL(redirect.headers.get('location'),url);
  }
  const id=url.pathname.match(/^\/video\/(BV[a-z\d]{10}|av\d+)\/?$/i)?.[1];
  if(!['m.bilibili.com','www.bilibili.com','bilibili.com'].includes(url.hostname)||!id) throw Error('请输入 B 站普通投稿视频链接。');
  const p=Number(url.searchParams.get('p')||1);
  if(!Number.isSafeInteger(p)||p<1) throw Error('分 P 编号无效。');
  const page=await fetch('https://www.bilibili.com/video/'+id+'?p='+p,{redirect:'manual'});
  if(!page.ok) throw Error('B 站暂未向本站提供此视频（'+page.status+'）。你也可以选择本地视频转换。');
  const html=await page.text();
  const embedded = name => {
    const marker = new RegExp('window\\.'+name+'\\s*=\\s*').exec(html);
    if (!marker) return null;
    const start=marker.index+marker[0].length;
    const end=html.indexOf('</script>',start);
    if (end<0) return null;
    const script=html.slice(start,end);
    const boundary=script.lastIndexOf('}');
    // The initial state is followed by additional JavaScript in some players.
    try {return JSON.parse(script.slice(0,boundary+1));} catch {}
    const separator=script.indexOf(';');
    try {return JSON.parse(script.slice(0,separator));} catch {return null;}
  };
  const view=embedded('__INITIAL_STATE__')?.videoData || await getData('/x/web-interface/view',id.startsWith('BV')?{bvid:id}:{aid:id.slice(2)});
  const part=view.pages?.find(row=>row.page===p);
  if(!part) throw Error('找不到这个分 P。');
  if(part.duration>900) throw Error('网页版目前支持 15 分钟以内的视频。');
  const play=embedded('__playinfo__')?.data || await getData('/x/player/playurl',{bvid:view.bvid,cid:part.cid,fnval:16,fnver:0,fourk:1});
  const track=(play.dash?.audio||[]).filter(t=>!t.codecs||t.codecs.startsWith('mp4a')).sort((a,b)=>b.bandwidth-a.bandwidth)[0];
  if(!track) throw Error('此视频没有可用的公开音轨。');
  const candidates=[track.baseUrl||track.base_url,...(track.backupUrl||track.backup_url||[])].filter(Boolean);
  for(const candidate of candidates){
    const cdn=new URL(candidate);
    if(cdn.protocol!=='https:'||!/(^|\.)(bilivideo\.(com|cn)|akamaized\.net)$/.test(cdn.hostname)) continue;
    const r=await fetch(cdn.href,{headers,redirect:'manual'});
    if(r.ok) return new Response(r.body,{headers:{'Content-Type':'audio/mp4','X-Title':encodeURIComponent(view.pages.length>1?view.title+' - '+part.part:view.title),'Cache-Control':'no-store'}});
  }
  throw Error('B 站暂未提供可读取的音轨，请稍后再试。');
}
export default {async fetch(request){
  const url=new URL(request.url);
  if(request.method!=='GET') return new Response(null,{status:405});
  if(assets[url.pathname]) {const [body,type]=assets[url.pathname];return new Response(body,{headers:{'Content-Type':type}});}
  if(url.pathname!='/audio')return new Response(null,{status:404});
  try{return await audio((url.searchParams.get('link')||'').slice(0,2048));}
  catch(e){return Response.json({error:e.message},{status:422});}
}};
