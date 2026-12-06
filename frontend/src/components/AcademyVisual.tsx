type Props={cue?:string;alt?:string;domain?:string};
export default function AcademyVisual({cue="",alt="",domain=""}:Props){
 const text=(domain+" "+cue).toLowerCase();
 let labels=["Input","Process","Check","Output"],title="Concept flow";
 if(/schedul|process|cpu|thread/.test(text)){labels=["Ready queue","Scheduler","CPU","Blocked / ready"];title="Process scheduling timeline";}
 else if(/neural|propagat|gradient|attention|transformer|tensor/.test(text)){labels=["Input","Weights","Activation","Prediction"];title="Neural network data flow";}
 else if(/database|sql|index|transaction|query plan/.test(text)){labels=["Query","Planner","Index / scan","Rows"];title="Database query lifecycle";}
 else if(/dns|tcp|tls|network|packet/.test(text)){labels=["DNS","TCP","TLS","HTTP"];title="Network request layers";}
 else if(/security|auth|permission|threat|encryption/.test(text)){labels=["Identity","Permission","Policy check","Resource"];title="Security decision boundary";}
 else if(/automation|workflow|pipeline|ci\/cd|orchestrat/.test(text)){labels=["Trigger","Validate","Execute","Verify"];title="Automation workflow";}
 else if(/reverse|disassembl|binary|decompil/.test(text)){labels=["Binary","Disassemble","Hypothesis","Cross-check"];title="Reverse engineering workflow";}
 else if(/memory|page|virtual|address|kernel|system call/.test(text)){labels=["Application","System call","Kernel","Hardware"];title="Operating system boundary flow";}
 else if(/tree|graph|travers|node/.test(text)){labels=["Start node","Visit neighbours","Track state","Finish"];title="Graph traversal flow";}
 else if(/algorithm|sorting|search|complexity|recursion/.test(text)){labels=["Input","Compare","Update state","Result"];title="Algorithm execution trace";}
 else if(/api|http|request|server|backend/.test(text)){labels=["Client","API boundary","Service","Database"];title="Request lifecycle";}
 else if(/browser|frontend|dom|html|css|javascript/.test(text)){labels=["Browser","API","Service","Storage"];title="Web application lifecycle";}
 const nodes=labels.map((label,index)=>({x:35+index*155,label}));
 return <div className="academy-visual" role="group" aria-label={alt||title}>
  <div className="eyebrow">ANIMATED CONCEPT MAP · {title.toUpperCase()}</div>
  <svg viewBox="0 0 650 150" role="img" aria-label={alt||title}>
   <title>{title}</title><desc>{alt||"A simplified animated flow showing how the concept moves through its main stages."}</desc>
   {nodes.slice(0,-1).map((node,index)=><g key={"edge"+index}><path d={"M "+(node.x+105)+" 65 H "+(node.x+145)} stroke="currentColor" strokeWidth="2" opacity=".55"/><path d={"M "+(node.x+137)+" 58 L "+(node.x+145)+" 65 L "+(node.x+137)+" 72"} fill="none" stroke="currentColor" strokeWidth="2" opacity=".65"/></g>)}
   {nodes.map((node,index)=><g key={node.label}><rect x={node.x} y="38" width="105" height="54" rx="12" fill="currentColor" opacity=".10" stroke="currentColor" strokeOpacity=".5"/><text x={node.x+52} y="69" textAnchor="middle" fontSize="11" fill="currentColor">{node.label}</text><text x={node.x+52} y="112" textAnchor="middle" fontSize="9" fill="currentColor" opacity=".65}>STAGE {index+1}</text></g>)}
   <circle className="academy-visual-pulse" cx="40" cy="22" r="5" fill="currentColor" />
  </svg>
  <small>{alt||"Follow the highlighted signal through each stage. Pause the animation and explain what changes at every boundary."}</small>
  <style>{`@keyframes academy-pulse{0%{transform:translateX(0)}75%{transform:translateX(465px)}100%{transform:translateX(0)}}.academy-visual-pulse{filter:drop-shadow(0 0 5px currentColor);animation:academy-pulse 5s ease-in-out infinite}@media(prefers-reduced-motion:reduce){.academy-visual-pulse{animation:none}}`}</style>
 </div>;
}
