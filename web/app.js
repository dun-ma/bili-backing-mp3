const el = id => document.getElementById(id);
let previous;
el('form').onsubmit = async event => {
  event.preventDefault();
  const button=el('convert'), status=el('status');
  if(button.disabled) return;
  button.disabled=true; el('result').hidden=true;
  el('player').pause(); status.textContent='正在获取视频音轨…';
  try {
    const resp=await fetch('/audio?link='+encodeURIComponent(el('link').value.trim()));
    if(!resp.ok) throw new Error((await resp.json()).error);
    const filename=decodeURIComponent(resp.headers.get('X-Title') || '伴奏')+'.mp3';
    const blob=await resp.blob();
    if(previous) URL.revokeObjectURL(previous);
    previous=URL.createObjectURL(blob);
    el('download').href=previous; el('download').download=filename;
    el('name').textContent=filename; el('player').src=previous;
    el('result').hidden=false; status.textContent='转换完成，可以试听或下载。';
  } catch(e) {status.textContent=e.message || '转换失败，请稍后再试。';}
  finally {button.disabled=false;}
};
