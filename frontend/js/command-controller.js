import {config,supported} from './config.js';
const normalize=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
export function validateProposal(data,commands){
 if(!data||typeof data!=='object'||Array.isArray(data)||Object.keys(data).sort().join(',')!=='codigo,duracion_ms,transcripcion,valido')throw new Error('Contrato JSON de propuesta inválido.');
 if(typeof data.valido!=='boolean'||typeof data.transcripcion!=='string'||data.transcripcion.length>300||!Number.isInteger(data.duracion_ms))throw new Error('Tipos de propuesta inválidos.');
 if(!data.valido){if(data.codigo!==null||data.duracion_ms!==0)throw new Error('Rechazo IA inconsistente.');throw new Error('La IA rechazó la instrucción. No se enviará ningún movimiento.');}
 if(!supported.includes(data.codigo)||!commands.some(c=>c.nombre===data.codigo&&c.activo!==false&&c.activo!==0)||data.duracion_ms<500||data.duracion_ms>1000)throw new Error('Código no autorizado o duración fuera de rango.');
 if(!data.transcripcion.trim()||/\b(no|nunca|jamas|ni|tampoco|luego|despues|primero|y|o|quizas|si)\b/.test(normalize(data.transcripcion)))throw new Error('Instrucción negada, múltiple o ambigua.');
 return Object.freeze({...data});
}
export class CommandController{
 constructor({send,stop,ready=()=>false,commands=()=>[],onState=()=>{},onLocal=()=>{},onError=()=>{},delay=ms=>new Promise(r=>setTimeout(r,ms)),now=()=>performance.now()}={}){Object.assign(this,{send,stop,ready,commands,onState,onLocal,onError,delay,now});this.state='DESARMADO';this.mode='LOCAL';this.epoch=0;this.proposal=null;this.busy=false;this.active=false;}
 setState(s){this.state=s;this.onState(s);}
 halt(next='DESARMADO'){const remote=this.mode==='AWS'&&(this.active||this.busy);this.epoch++;this.proposal=null;this.active=false;this.setState(next);if(remote)Promise.resolve().then(()=>this.stop()).catch(e=>this.onError(e));}
 setMode(mode){this.halt();this.mode=mode;}
 async propose(work){if(this.busy)throw new Error('Espera la parada pendiente antes de interpretar.');this.halt();const epoch=this.epoch;this.setState('INTERPRETANDO');try{const result=await work();if(epoch!==this.epoch)return null;const p=validateProposal(result.propuesta,this.commands());this.proposal={value:p,expires:this.now()+config.proposalMs};this.setState('PROPUESTA');return result;}catch(e){if(epoch===this.epoch){this.halt('ERROR');this.onError(e);}return null;}}
 async confirm(){const entry=this.proposal;if(!entry||entry.expires<this.now()){this.halt();throw new Error('No hay propuesta vigente. Interpreta nuevamente.');}if(this.busy)throw new Error('Solicitud pendiente.');const remote=this.mode==='AWS';if(remote&&!this.ready()){this.halt();throw new Error('Faltan reserva o canales autorizados.');}const p=validateProposal(entry.value,this.commands());const epoch=this.epoch;this.proposal=null;this.busy=true;this.setState('CONFIRMADO');
  try{
   if(remote){if(p.codigo==='DETENER')await this.stop();else await this.send(p.codigo);}else this.onLocal(p.codigo);
   if(epoch!==this.epoch)return;
   if(p.codigo!=='DETENER'){this.active=true;await this.delay(p.duracion_ms);if(epoch!==this.epoch)return;if(remote)await this.stop();else this.onLocal('DETENER');}
   if(epoch===this.epoch){this.active=false;this.setState('DESARMADO');}
  }catch(e){if(epoch===this.epoch){this.halt('ERROR');this.onError(e);}}
  finally{this.busy=false;if(remote&&epoch!==this.epoch)try{await this.stop();}catch(e){this.onError(e);}}
 }
}
