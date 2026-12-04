export const $=id=>document.getElementById(id);
export const text=(id,value)=>{$(id).textContent=String(value);};
export const notice=message=>text('notice',message);
export function log(message){const li=document.createElement('li');li.textContent=new Date().toLocaleTimeString('es-MX')+' · '+message;$('log').prepend(li);while($('log').children.length>80)$('log').lastChild.remove();}
export function wave(values,elapsed){const canvas=$('wave'),ctx=canvas.getContext('2d');if(!ctx)return;ctx.clearRect(0,0,canvas.width,canvas.height);ctx.strokeStyle='#f5bf42';ctx.lineWidth=2;ctx.beginPath();values.forEach((v,i)=>{const x=i*canvas.width/values.length,y=v/255*canvas.height;i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();text('audio-time',(elapsed/1000).toFixed(1)+' / 8 s');}
export function proposal(value){text('proposal-json',value?JSON.stringify(value,null,2):'Sin propuesta vigente.');text('transcription',value?.transcripcion||'La transcripción aparecerá después de interpretar.');}
