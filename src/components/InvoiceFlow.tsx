import { Inbox, ScanLine, GitCompareArrows, UserRoundCheck, Database, MailQuestion } from "lucide-react";

type FlowProps = {
  step: number;
  held: boolean;
  resolution: "confirmed" | "disputed" | null;
  running: boolean;
};

export function InvoiceFlow({step, held, resolution, running}: FlowProps) {
  const current = step === 4 && resolution === "disputed" ? 5 : step;
  const nodes = [
    {name:"AP inbox", record:"INV-418.pdf", icon:Inbox},
    {name:"Capture", record:"20 × R125", icon:ScanLine},
    {name:"Match records", record:"PO-731 / GR-84", icon:GitCompareArrows},
    {name:"Receiving", record:"Verify 2 cartons", icon:UserRoundCheck},
    {name:"ERP draft", record:"Finance approval", icon:Database},
    {name:"Supplier query", record:"Invoice on hold", icon:MailQuestion},
  ];
  const route = held ? [0,1,2,3,resolution==="disputed"?5:4] : [0,1,2,4];
  const completed = route.slice(0,route.indexOf(current));
  function diagram(mobile:boolean){
    const coords=mobile ? [[82,50],[82,147],[82,244],[246,339],[82,468],[246,468]] : [[85,91],[270,91],[465,91],[655,212],[845,91],[845,212]];
    const halfWidth=mobile?64:73;
    const edges=[[0,1],[1,2],[2,4],[2,3],[3,4],[3,5]];
    return <svg className={mobile?"flow-mobile":"flow-desktop"} viewBox={mobile?"0 0 328 520":"0 0 938 282"} aria-hidden="true">
      {edges.map(([from,to])=>{
        const [x,y]=coords[from], [a,b]=coords[to];
        const d=mobile ? `M${x} ${y+35} C${x} ${(y+b)/2} ${a} ${(y+b)/2} ${a} ${b-35}` : `M${x+halfWidth} ${y} C${(x+a)/2} ${y} ${(x+a)/2} ${b} ${a-halfWidth} ${b}`;
        const chosen = route[route.indexOf(from)+1]===to && route.includes(from);
        const active = chosen && current===from && running;
        return <g key={from+"-"+to}><path d={d} className={chosen && (completed.includes(from)||active)?"wire used":"wire"}/>{active&&<path d={d} pathLength="100" className="wire packet"/>}</g>
      })}
      {nodes.map(({name,record,icon:Icon},i)=>{
        const [x,y]=coords[i];
        return <g key={name} className={current===i?"flow-node current":completed.includes(i)?"flow-node done":"flow-node"} transform={`translate(${x},${y})`}>
          <rect x={-halfWidth} y="-35" width={halfWidth*2} height="70" rx="9"/>
          <Icon x={-halfWidth+10} y="-23" width="18" height="18"/>
          <text x={-halfWidth+10} y="10">{name}</text><text className="flow-record" x={-halfWidth+10} y="26">{record}</text>
        </g>
      })}
    </svg>
  }
  return <figure className="flow-board" aria-label="Invoice moves from inbox through capture and matching. Matching receipts go to Finance. Differences go to Receiving for correction or a supplier query.">
    <figcaption><span>Invoice routing</span><small>{current===3?"Awaiting receiving":step===4?"Run complete":running?"Transferring data":"Ready / paused"}</small></figcaption>
    {diagram(false)}{diagram(true)}
  </figure>
}
