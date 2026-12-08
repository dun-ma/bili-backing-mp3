importScripts('/lame.js');
onmessage = ({data:{channels,rate}}) => {
  const enc=new lamejs.Mp3Encoder(channels.length,rate,192), parts=[];
  for(let i=0;i<channels[0].length;i+=1152){
    const block=channels.map(ch=>Int16Array.from(ch.subarray(i,i+1152),v=>Math.round(Math.max(-1,Math.min(1,v))*(v<0?32768:32767))));
    const bytes=enc.encodeBuffer(...block);
    if(bytes.length) parts.push(new Uint8Array(bytes));
  }
  parts.push(new Uint8Array(enc.flush()));
  postMessage(parts,parts.map(p=>p.buffer));
};
