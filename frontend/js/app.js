import {config,supported,examples} from './config.js';
import {API} from './api-client.js';
import {AIClient} from './ai-client.js';
import {AudioManager} from './audio-manager.js';
import {CommandController} from './command-controller.js';
import {Channel} from './ws-client.js';
import {StopGate,uniqueMovementEvent} from './stop-gate.js';
import {$,text,notice,log,wave,proposal} from './ui.js';

const api=new API(({method,path,status})=>{text('http-result',`HTTP ${status} · ${method} ${path}`);log(`HTTP ${status} · ${method} ${path}`);});
const ai=new AIClient();let lease=null,blob=null,preview=null,sessionEpoch=0,demo=false,controller;
const synthetic=supported.map(nombre=>({nombre,activo:true})),seen=new Set();
const ready=()=>Boolean(api.token&&api.unit===25&&lease&&monitor.ready&&control.ready&&$('no-hardware').checked);
const error=e=>{notice(e.message||String(e));log(e.message||String(e));};
const gate=new StopGate({key:()=>`${sessionEpoch}:${api.unit}:${lease}`,send:()=>api.stop()});
const stopRemote=async()=>{if(!api.token||!api.unit)return;await gate.request();log('DETENER aceptado por API; ejecución física no comprobada.');};
const monitor=new Channel({onStatus:s=>{text('ws-state',s);render();},onFault:e=>{invalidate();error(e);},onEvent:d=>{if(!uniqueMovementEvent(seen,d))return;text('last-event',`${d.tipo} · ${d.comando||'—'} · unidad ${d.id_vehiculo??d.estado?.id_vehiculo??25}`);if(d.tipo==='movimiento')log(`WSS · ${d.comando} · unidad ${d.id_vehiculo}`);}});
const control=new Channel({onFault:e=>{invalidate();lease=null;error(e);render();},onEvent:d=>{if(d.tipo==='control_cerrado'||d.tipo==='control_revocado'){lease=null;invalidate();notice('Reserva terminada; vuelve a reservar explícitamente.');render();}}});
controller=new CommandController({commands:()=>demo?synthetic:api.commands,ready,send:async name=>{gate.invalidate();text('requested',name);try{return await api.move(name);}finally{gate.invalidate();}},stop:stopRemote,onState:s=>{text('state',s);render();},onLocal:name=>{text('requested',`LOCAL · ${name}`);log(`Simulación local: ${name}; no se envía a AWS.`);},onError:e=>{controller.mode='LOCAL';error(e);render();}});
const audio=new AudioManager({onWave:wave,onLimit:()=>finishAudio(),onError:e=>{controller.halt('ERROR');error(e);render();}});
function render(){
 const pending=Boolean(controller?.proposal),busy=Boolean(controller?.busy),recording=audio?.recording,thinking=controller?.state==='INTERPRETANDO';
 for(const button of $('demo-examples').children)button.disabled=busy;
 $('confirm').disabled=!pending||busy; $('record').disabled=busy||recording||controller?.state==='INTERPRETANDO';
 $('finish').disabled=!recording;$('cancel-record').disabled=!recording&&!blob;
 $('interpret').disabled=!blob||busy||recording||thinking;$('interpret-text').disabled=busy||recording||thinking;
 $('enable').disabled=!ready()||demo||busy;$('enable').checked=controller?.mode==='AWS';
 $('reserve').disabled=!api.token||api.unit!==25||lease!==null||!$('no-hardware').checked||!monitor.ready;
 $('release').disabled=lease===null; $('unit').disabled=lease!==null||busy;
 text('mode-label',controller?.mode==='AWS'?'AWS · confirmación individual':'LOCAL · confirmar sólo simula');
 text('readiness',ready()?'Reserva y canales autorizados. Habilita AWS si deseas enviar.':api.token?'Selecciona la unidad, confirma que no tiene hardware y reserva para enviar.':'');
 if(!pending){text('expiry','Las propuestas caducan a los 30 segundos.');proposal(null);text('proposal-code','Sin propuesta vigente.');}
}
function clearAudio(){audio.cancel();blob=null;if(preview){URL.revokeObjectURL(preview);preview=null;}$('audio-preview').removeAttribute('src');$('audio-preview').hidden=true;text('record-state','Listo para escucharte');$('mic-icon').classList.remove('recording');}
function invalidate(){ai.cancel();audio.cancel();controller.halt();$('enable').checked=false;controller.mode='LOCAL';render();}
function cancelProposal(){ai.cancel();controller.halt();render();}
async function finishAudio(){try{const result=await audio.stop();if(!result)return;blob=result.blob;if(preview)URL.revokeObjectURL(preview);preview=URL.createObjectURL(blob);$('audio-preview').src=preview;$('audio-preview').hidden=false;controller.halt();text('record-state','Audio listo · revisa antes de interpretar');text('audio-time',`${(result.durationMs/1000).toFixed(1)} s`);$('mic-icon').classList.remove('recording');render();}catch(e){error(e);render();}}
$('record').onclick=async()=>{cancelProposal();clearAudio();try{if(await audio.start()){controller.setState('GRABANDO');text('record-state','Escuchando una instrucción…');$('mic-icon').classList.add('recording');render();}}catch(e){controller.halt('ERROR');error(e);render();}};
$('finish').onclick=finishAudio;$('cancel-record').onclick=()=>{cancelProposal();clearAudio();render();};
async function interpret(useText){
 demo=false;cancelProposal();const input=useText?{text:$('text-input').value}:{blob};
 const result=await controller.propose(()=>ai.interpret({...input,provider:$('provider').value,unit:api.unit,token:api.token,consent:$('consent').checked}));
 if(result){proposal(result.propuesta);const c=api.command(result.propuesta.codigo);text('proposal-code',`${result.propuesta.codigo} · ID real ${c?.id_comando??'—'} · ${result.propuesta.duracion_ms} ms`);text('latency',`${result.latencia_ms} ms · ${result.proveedor} · ${result.entrada}`);notice('Revisa la transcripción y confirma una sola vez.');log('Propuesta IA validada; pendiente de confirmación humana.');}render();
}
$('interpret').onclick=()=>interpret(false);$('interpret-text').onclick=()=>interpret(true);
$('confirm').onclick=async()=>{try{await controller.confirm();}catch(e){error(e);}render();};
$('cancel-proposal').onclick=()=>{cancelProposal();notice('Propuesta descartada.');};
$('provider').onchange=()=>{invalidate();clearAudio();$('consent').checked=false;notice('Proveedor cambiado. Vuelve a interpretar y autorizar el envío.');render();health();};
$('consent').onchange=()=>{if(!$('consent').checked)cancelProposal();};
$('enable').onchange=()=>{if($('enable').checked&&ready()&&!demo){controller.setMode('AWS');notice('AWS habilitado. Cada propuesta necesita confirmación.');}else controller.setMode('LOCAL');render();};
$('local').onclick=()=>{invalidate();notice('Modo LOCAL; las instrucciones de voz sólo simulan.');};
async function directStop(){ai.cancel();clearAudio();controller.halt();if(api.unit&&api.token){try{await stopRemote();notice('DETENER aceptado por API. No confirma movimiento físico.');}catch(e){error(new Error('STOP remoto sin confirmar: '+e.message));}}else notice('Detenido localmente. No existe sesión remota.');render();}
$('stop').onclick=directStop;document.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();directStop();}});
for(const [phrase,code] of examples){const tr=document.createElement('tr');for(const value of [phrase,code,'Revisar y confirmar · 500 ms']){const td=document.createElement('td');td.textContent=value;tr.append(td);}$('phrases').append(tr);const button=document.createElement('button');button.textContent=phrase;button.onclick=async()=>{invalidate();clearAudio();demo=true;const result=await controller.propose(async()=>({propuesta:{valido:true,transcripcion:phrase,codigo:code,duracion_ms:500}}));if(result){proposal(result.propuesta);text('proposal-code','EJEMPLO SINTÉTICO · sin IA ni AWS');text('latency','Sin medición · ejemplo sintético');notice('Demostración LOCAL. Confirmar sólo simula.');}render();};$('demo-examples').append(button);}
$('login').onsubmit=async e=>{e.preventDefault();const epoch=++sessionEpoch;invalidate();try{const user=await api.login($('email').value.trim(),$('password').value);$('password').value='';if(epoch!==sessionEpoch)return;const result=await api.units();const units=(result.vehiculos||[]).filter(u=>Number(u.id_vehiculo)===25);$('unit').replaceChildren(new Option('Selecciona unidad',''));for(const unit of units)$('unit').append(new Option(`${unit.numero_serie||unit.vehiculo||'Unidad de software'} · ID 25`,'25'));$('unit-controls').hidden=false;$('login').hidden=true;text('account-state',`${user.nombre} · ${user.rol}. Sesión sólo en memoria.`);notice(units.length?'Selecciona la unidad de prueba.':'Esta cuenta no tiene asignada la unidad 25.');}catch(e){error(e);}render();};
async function release(){invalidate();if(lease!==null){const id=lease;try{await stopRemote();await api.closeLease(id);lease=null;control.close();notice('Reserva liberada.');}catch(e){error(new Error('Liberación sin confirmar: '+e.message));}}render();}
$('unit').onchange=async()=>{await release();monitor.close();api.unit=null;api.commands=[];demo=false;if($('unit').value==='25'){const epoch=sessionEpoch;try{const commands=await api.catalog(25);if(epoch!==sessionEpoch)return;api.unit=25;api.commands=commands;gate.invalidate();text('catalog','Catálogo real: '+commands.filter(c=>c.activo!==false&&c.activo!==0).map(c=>`${c.nombre} (ID ${c.id_comando})`).join(' · '));await monitor.open('/ws/vehiculos/25',api.token,25);notice('Observación WSS autorizada. Reservar sólo es necesario para enviar.');}catch(e){error(e);}}render();};
$('no-hardware').onchange=()=>{if(!$('no-hardware').checked)release();render();};
$('reserve').onclick=async()=>{if(!$('no-hardware').checked||api.unit!==25)return;const epoch=sessionEpoch;$('reserve').disabled=true;try{const r=await api.reserve();if(epoch!==sessionEpoch){await api.closeLease(r.id_control);return;}lease=r.id_control;gate.invalidate();await control.open(`/ws/control/${lease}`,api.token,25,{control:true});notice('Reserva activa. Puedes habilitar AWS; la IA sólo propone.');}catch(e){error(e);}render();};
$('release').onclick=release;
$('logout').onclick=async()=>{await release();sessionEpoch++;invalidate();monitor.close();control.close();try{await api.logout();}catch(e){error(e);}$('login').hidden=false;$('unit-controls').hidden=true;text('account-state','Sesión cerrada.');render();};
async function health(){const results=await Promise.allSettled([api.request('/',{auth:false}),api.request('/health/db',{auth:false}),ai.health()]);text('api-state',results[0].status==='fulfilled'?'Disponible':'Sin respuesta');text('db-state',results[1].status==='fulfilled'&&results[1].value.conectado?'Disponible':'Sin verificar');text('ai-state',results[2].status==='fulfilled'?(results[2].value.proveedores?.[$('provider').value]?'Configurado · falta prueba real':'Falta configurar proveedor'):'Servicio auxiliar no disponible');log('Consulta de servicios terminada; disponibilidad IA no confirma cuota del proveedor.');}
$('health').onclick=health;
for(const event of ['offline','pagehide'])window.addEventListener(event,()=>{invalidate();clearAudio();notice('Sesión desarmada. No se garantiza STOP remoto sin conexión.');});
document.addEventListener('visibilitychange',()=>{if(document.hidden){invalidate();clearAudio();}});
window.addEventListener('blur',()=>{if(controller.mode==='AWS'||controller.state==='INTERPRETANDO'||controller.proposal)invalidate();});
setInterval(()=>{const p=controller.proposal;if(p){const remaining=Math.ceil((p.expires-performance.now())/1000);text('expiry',`Propuesta vigente: ${Math.max(0,remaining)} s`);if(remaining<=0){cancelProposal();notice('Propuesta caducada. Interpreta nuevamente.');}}},250);
$('export').onclick=()=>{const data={actividad:'5.3',fecha:new Date().toISOString(),modo:controller.mode,unidad:api.unit,estado:controller.state,ejecucion_fisica_comprobada:false,bitacora:[...$('log').children].map(x=>x.textContent)};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='resultados-voz-iot.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
render();health();
