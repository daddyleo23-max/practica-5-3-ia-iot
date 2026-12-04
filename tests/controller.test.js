import test from 'node:test';
import assert from 'node:assert/strict';
import {CommandController,validateProposal} from '../frontend/js/command-controller.js';
const commands=[{nombre:'ADELANTE',activo:true},{nombre:'DETENER',activo:true}];
const p={valido:true,transcripcion:'Avanza un poco',codigo:'ADELANTE',duracion_ms:500};
const make=opts=>new CommandController({commands:()=>commands,delay:async()=>{},...opts});
test('JSON estricto rechaza tipos, extras, duraciones, negaciones y catálogo',()=>{
 for(const bad of [{...p,valido:1},{...p,duracion_ms:'500'},{...p,duracion_ms:-1},{...p,duracion_ms:1001},{...p,codigo:'LUCES'},{...p,extra:1},{...p,transcripcion:'No avances'},{...p,transcripcion:'Avanza y gira'}])assert.throws(()=>validateProposal(bad,commands));
 assert.deepEqual(validateProposal(p,commands),p);
});
test('LOCAL simula pulso y STOP, no llama REST',async()=>{const calls=[];let remote=0;const c=make({send:()=>remote++,stop:()=>remote++,onLocal:v=>calls.push(v)});await c.propose(async()=>({propuesta:p}));await c.confirm();assert.deepEqual(calls,['ADELANTE','DETENER']);assert.equal(remote,0);});
test('confirmación remota única y STOP al terminar',async()=>{const calls=[];const c=make({ready:()=>true,send:async v=>calls.push(v),stop:async()=>calls.push('DETENER')});c.setMode('AWS');await c.propose(async()=>({propuesta:p}));await c.confirm();await assert.rejects(c.confirm());assert.deepEqual(calls,['ADELANTE','DETENER']);});
test('cancelación descarta propuesta IA tardía',async()=>{let resolve;const work=new Promise(r=>resolve=r),c=make();const task=c.propose(()=>work);c.halt();resolve({propuesta:p});await task;assert.equal(c.proposal,null);assert.equal(c.state,'DESARMADO');});
test('caducidad exige interpretar nuevamente',async()=>{let now=0;const c=make({now:()=>now});await c.propose(async()=>({propuesta:p}));now=31000;await assert.rejects(c.confirm());assert.equal(c.proposal,null);});
test('STOP antes de aceptación HTTP tardía fuerza otra parada',async()=>{const calls=[];let resolve;const sent=new Promise(r=>resolve=r);const c=make({ready:()=>true,send:()=>{calls.push('ADELANTE');return sent;},stop:async()=>calls.push('DETENER')});c.setMode('AWS');await c.propose(async()=>({propuesta:p}));const task=c.confirm();c.halt();await Promise.resolve();resolve();await task;assert.equal(calls[0],'ADELANTE');assert.ok(calls.filter(v=>v==='DETENER').length>=2);assert.equal(c.proposal,null);});
test('sin reserva no envía; cambiar modo invalida',async()=>{let sent=0;const c=make({ready:()=>false,send:()=>sent++});c.setMode('AWS');await c.propose(async()=>({propuesta:p}));await assert.rejects(c.confirm());assert.equal(sent,0);await c.propose(async()=>({propuesta:p}));c.setMode('LOCAL');assert.equal(c.proposal,null);});
test('fallo REST invalida y solicita STOP sin reintentar movimiento',async()=>{let moves=0,stops=0;const c=make({ready:()=>true,send:async()=>{moves++;throw Error('REST failed');},stop:async()=>stops++});c.setMode('AWS');await c.propose(async()=>({propuesta:p}));await c.confirm();assert.equal(moves,1);assert.ok(stops>=1);assert.equal(c.proposal,null);assert.equal(c.state,'ERROR');});
