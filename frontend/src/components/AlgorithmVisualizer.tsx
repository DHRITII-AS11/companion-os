import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from "lucide-react";

type Step = Record<string, any>;
type Props = { steps: Step[]; activeStep?: number; onStepChange?: (index:number)=>void };

const labelize=(value:string)=>value.replaceAll("_"," ").replaceAll("-"," ").replace(/\b\w/g,c=>c.toUpperCase());
const isScalar=(value:any)=>value===null||["string","number","boolean"].includes(typeof value);

export default function AlgorithmVisualizer({steps,activeStep=-1,onStepChange}:Props){
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false);
 useEffect(()=>{if(Number.isInteger(activeStep)&&activeStep>=0&&activeStep<steps.length)setIndex(activeStep);},[activeStep,steps.length]);
 useEffect(()=>{if(!playing||steps.length<2)return;const timer=window.setInterval(()=>setIndex(current=>{const next=(current+1)%steps.length;onStepChange?.(next);return next;}),1350);return()=>window.clearInterval(timer);},[playing,steps.length,onStepChange]);
 useEffect(()=>{if(index>=steps.length)setIndex(Math.max(0,steps.length-1));},[index,steps.length]);
 const step=steps[index]||{};
 const array=useMemo(()=>[step.array,step.values,step.heap,step.edge,step.loaded_pages,step.items,step.components,step.data_stores,step.failure_modes,step.result_array,step.order,step.result].find(Array.isArray) as any[]|undefined,[step]);
 const pointers=useMemo(()=>["left","right","slow","fast","current","pivot","mid","index","i","j","lo","hi"].filter(key=>Number.isInteger(step[key])).map(key=>({key,value:step[key]})),[step]);
 const queue=Array.isArray(step.queue)?step.queue:null;
 const stack=Array.isArray(step.stack)?step.stack:null;
 const table=Array.isArray(step.dp)?step.dp:Array.isArray(step.table)?step.table:null;
 const graphValues=[...(Array.isArray(step.visited)?step.visited:[]),...(Array.isArray(step.output)?step.output:[]),...(Array.isArray(step.queue)?step.queue:[]),...(Array.isArray(step.stack)?step.stack:[])];
 const graphNodes=Array.from(new Set(graphValues.filter(v=>isScalar(v)&&v!==null).map(String)));
 const edges=Array.isArray(step.edges)?step.edges:(Array.isArray(step.edge)?[step.edge]:[]);
 const objectEntries=Object.entries(step).filter(([key,value])=>!(["step","action","array","values","heap","edge","loaded_pages","items","components","data_stores","failure_modes","result_array","order","result","queue","stack","dp","table","visited","output","edges","edge","nodes"].includes(key))&&isScalar(value));
 const move=(next:number)=>{const bounded=Math.max(0,Math.min(steps.length-1,next));setIndex(bounded);onStepChange?.(bounded);};
 if(!steps.length)return <div className="algorithm-visualizer-empty">No visualization trace is available for this problem yet.</div>;
 return <section className="algorithm-visualizer">
  <header><div><span className="eyebrow">LIVE ALGORITHM STATE</span><b>Step {index+1} of {steps.length}</b></div><div className="visualizer-controls"><button onClick={()=>move(0)} title="Restart"><RotateCcw size={13}/></button><button onClick={()=>move(index-1)} disabled={index===0} title="Previous"><ChevronLeft size={14}/></button><button onClick={()=>setPlaying(v=>!v)} title={playing?"Pause":"Autoplay"}>{playing?<Pause size={13}/>:<Play size={13}/>}</button><button onClick={()=>move(index+1)} disabled={index===steps.length-1} title="Next"><ChevronRight size={14}/></button></div></header>
  <div className="visualizer-progress"><i style={{width:`${((index+1)/steps.length)*100}%`}}/></div>
  {step.action&&<p className="visualizer-action">{step.action}</p>}
  {array&&<div className="visualizer-section"><b>Array / Sequence</b><div className="visualizer-array">{array.map((value,i)=>{const active=pointers.filter(p=>p.value===i);return <div className={active.length?"active":""} key={i}><small>{i}</small><strong>{String(value)}</strong>{active.length>0&&<em>{active.map(p=>p.key).join(" · ")}</em>}</div>;})}</div></div>}
  {queue&&<div className="visualizer-section"><b>Queue · FIFO</b><div className="visualizer-queue"><span>FRONT</span>{queue.map((value,i)=><i key={i}>{String(value)}</i>)}<span>BACK</span></div></div>}
  {stack&&<div className="visualizer-section"><b>Stack · LIFO</b><div className="visualizer-stack">{[...stack].reverse().map((value,i)=><i key={i}>{String(value)}</i>)}</div></div>}
  {table&&<div className="visualizer-section"><b>Dynamic Programming Table</b><div className="visualizer-table">{table.map((row:any[],i:number)=><div key={i}>{(Array.isArray(row)?row:[row]).map((value:any,j:number)=><i key={j}>{String(value)}</i>)}</div>)}</div></div>}
  {step.frequency&&typeof step.frequency==="object"&&<div className="visualizer-section"><b>Frequency Map</b><div className="visualizer-map">{Object.entries(step.frequency).map(([key,value])=><span key={key}>{key}<b>{String(value)}</b></span>)}</div></div>}
  {step.seen&&typeof step.seen==="object"&&<div className="visualizer-section"><b>Hash Map</b><div className="visualizer-map">{Object.entries(step.seen).length?Object.entries(step.seen).map(([key,value])=><span key={key}>{key}<b>{String(value)}</b></span>):<small>Empty</small>}</div></div>}
  {step.parent&&Array.isArray(step.parent)&&<div className="visualizer-section"><b>Disjoint Set Parent Array</b><div className="visualizer-array">{step.parent.map((value:any,i:number)=><div key={i}><small>{i}</small><strong>{String(value)}</strong></div>)}</div></div>}
  {graphNodes.length>0&&<div className="visualizer-section"><b>Graph Traversal State</b><div className="visualizer-graph"><svg viewBox="0 0 320 190" role="img" aria-label="Graph traversal state">{edges.map((edge:any,i:number)=>{const a=Array.isArray(edge)?String(edge[0]):String(edge.u),b=Array.isArray(edge)?String(edge[1]):String(edge.v);const ai=graphNodes.indexOf(a),bi=graphNodes.indexOf(b);if(ai<0||bi<0)return null;const point=(n:number)=>({x:160+112*Math.cos((2*Math.PI*n/Math.max(1,graphNodes.length))-.9),y:94+67*Math.sin((2*Math.PI*n/Math.max(1,graphNodes.length))-.9)});const p1=point(ai),p2=point(bi);return <line key={i} x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y}/>;})}{graphNodes.map((node,i)=>{const x=160+112*Math.cos((2*Math.PI*i/Math.max(1,graphNodes.length))-.9),y=94+67*Math.sin((2*Math.PI*i/Math.max(1,graphNodes.length))-.9);const visited=(step.visited||[]).map(String).includes(node),current=String(step.node??step.current??step.vertex??"")===node;return <g key={node}><circle cx={x} cy={y} r="15" className={current?"current":visited?"visited":""}/><text x={x} y={y+4}>{node}</text></g>;})}</svg><div className="visualizer-legend"><span>Visited {step.visited?.length||0}</span><span>Output {(step.output||[]).join(" → ")||"—"}</span></div></div></div>}
  {objectEntries.length>0&&<div className="visualizer-metrics">{objectEntries.map(([key,value])=><div key={key}><small>{labelize(key)}</small><b>{typeof value==="object"?JSON.stringify(value):String(value)}</b></div>)}</div>}
  {step.result!==undefined&&!Array.isArray(step.result)&&<div className="visualizer-result"><small>RESULT / INVARIANT</small><b>{String(step.result)}</b></div>}
  <input aria-label="Visualization step" className="visualizer-scrubber" type="range" min="0" max={Math.max(0,steps.length-1)} value={index} onChange={e=>move(Number(e.target.value))}/>
 </section>;
}
