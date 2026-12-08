const el = id => document.getElementById(id);
let previous, context;
function encode(buffer) {
  return new Promise((resolve,reject) => {
    const worker = new Worker('/encode.js');
    worker.onerror = () => { worker.terminate(); reject(new Error('MP3 编码失败，请重试。')); };
    worker.onmessage = ({data}) => {
      worker.terminate();
      resolve(new Blob(data, {type:'audio/mpeg'}));
    };
    const channels = Array.from({length:Math.min(2,buffer.numberOfChannels)}, (_,i)=>buffer.getChannelData(i));
    worker.postMessage({channels,rate:buffer.sampleRate});
  });
}
for (const radio of document.querySelectorAll('input[name="mode"]')) {
  radio.onchange = () => {
    const fileMode = radio.value === 'file';
    el('fileBox').hidden = !fileMode;
    el('linkBox').hidden = fileMode;
    el('link').required = !fileMode;
    el('file').required = fileMode;
    el('status').textContent = '';
    el('result').hidden = true;
    el('player').pause();
  };
}
el('form').onsubmit = async event => {
  event.preventDefault();
  const button=el('convert'), status=el('status');
  if(button.disabled) return;
  button.disabled=true; document.querySelector('fieldset').disabled=true; el('result').hidden=true;
  el('player').pause(); status.textContent='正在获取视频音轨…';
  try {
    let filename, raw, blob;
    if (!el('fileBox').hidden) {
      const file = el('file').files[0];
      if (!file || file.size > 160 * 1024 * 1024) throw new Error('请选择小于 160 MB 的文件。');
      filename = file.name.replace(/\.[^.]+$/, '') + '.mp3';
      raw = await file.arrayBuffer();
    } else {
      const resp = await fetch('/audio?link='+encodeURIComponent(el('link').value.trim()));
      if (!resp.ok) throw new Error((await resp.json()).error);
      filename = decodeURIComponent(resp.headers.get('X-Title') || '伴奏') + '.mp3';
      if (resp.headers.get('Content-Type') === 'audio/mpeg') blob = await resp.blob();
      else raw = await resp.arrayBuffer();
    }
    if (!blob) {
      status.textContent='正在转换为 MP3…';
      context=new (window.AudioContext || window.webkitAudioContext)({sampleRate:44100});
      const decoded=await context.decodeAudioData(raw).catch(()=>{ throw new Error("浏览器无法解码此音轨，请尝试 MP4（AAC 音频）或 WebM 文件。"); });
      blob=await encode(decoded);
    }
    if(previous) URL.revokeObjectURL(previous);
    previous=URL.createObjectURL(blob);
    el('download').href=previous; el('download').download=filename;
    el('name').textContent=filename; el('player').src=previous;
    el('result').hidden=false; status.textContent='转换完成，可以试听或下载。';
  } catch(e) {status.textContent=e.message || '转换失败，请稍后再试。';}
  finally {if(context){await context.close().catch(()=>{});context=null;}button.disabled=false; document.querySelector('fieldset').disabled=false;}
};
