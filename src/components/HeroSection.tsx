import {
  ArrowUpRight,
  ArrowRight,
  ShieldCheck,
  Timer,
  GitBranch,
} from "lucide-react";
import { HeroPipeline } from "./HeroPipeline";
export function HeroSection() {
  return (
    <section id="top" className="hero">
      <svg className="workflow-art" aria-hidden="true" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
        <defs><linearGradient id="signal" x2="1" y2=".15" gradientUnits="objectBoundingBox"><stop stopColor="#286d80"/><stop offset=".46" stopColor="#4ed1ba"/><stop offset="1" stopColor="#2380af"/></linearGradient></defs>
        {Array.from({length:18},(_,i)=>{
          const y=560+i*9;
          const path='M-100 '+y+' C220 '+y+' 290 '+(830-i*3)+' 520 '+(830-i*3)+' S830 '+(252+i*5)+' 1000 '+(252+i*5)+' S1350 '+(56+i*7)+' 1700 '+(56+i*7);
          return <g key={i}><path d={path} fill="none" stroke="url(#signal)" strokeWidth={i%4===0?1.7:0.8}/>{i%5===0&&<path className="signal-flow" d={path} pathLength="100" fill="none" stroke="#b3fff0" strokeWidth="2" strokeDasharray="1 99" style={{animationDelay:-i+"s"}}/>}</g>
        })}
      </svg>
      <div className="wrap herogrid">
        <div>
          <div className="eyebrow">
            <i /> South African automation consultancy
          </div>
          <h1>
            Deterministic Automation.
            <br />
            <em>Intelligent Scale.</em>
          </h1>
          <p>
            We help operations teams spend less time checking documents,
            rekeying data and chasing approvals. We find the right work to
            automate, build it into your existing systems and stay accountable
            for how it runs.
          </p>
          <div className="actions">
            <a className="cta" href="#audit">
              Book an Architecture Audit <ArrowUpRight size={16} />
            </a>
            <a className="secondary" href="#sandbox">
              Try a workflow decision <ArrowRight size={15} />
            </a>
          </div>
        </div>
        <HeroPipeline />
      </div>
      <div className="wrap trust">
        <span>
          <ShieldCheck /> Human approval where it matters
        </span>
        <span>
          <Timer /> Workflows measured before and after
        </span>
        <span>
          <GitBranch /> One team from design to operation
        </span>
      </div>
    </section>
  );
}
