import { InvoiceFlow } from "./InvoiceFlow";
import { useEffect, useState } from "react";
import {
  Inbox,
  ScanLine,
  GitCompareArrows,
  UserRoundCheck,
  Database,

} from "lucide-react";

const stages = [
  { name: "Intake", icon: Inbox },
  { name: "Capture", icon: ScanLine },
  { name: "Match", icon: GitCompareArrows },
  { name: "Review", icon: UserRoundCheck },
  { name: "ERP handoff", icon: Database },
];
export function InvoiceRun() {
  const [received, setReceived] = useState(18);
  const [step, setStep] = useState(0);
  const [resolution, setResolution] = useState<"confirmed" | "disputed" | null>(
    null,
  );
  const held = received !== 20;
  const [running,setRunning] = useState(false);
  useEffect(()=>{
    if (!running) return;
    const timer=window.setTimeout(()=>{
      const next=step===2 && !held ? 4 : step+1;
      setStep(next);
      if (next>=3) setRunning(false);
    },1800);
    return ()=>window.clearTimeout(timer);
  },[step,held,running]);
  const finalReceipt = resolution === "confirmed" ? 20 : received;
  const evidence = [
    "The AP mailbox receives invoice INV-418 from a packaging supplier. The intake bot opens a case and links the original invoice.",
    "The capture service reads PO-731, item CT-20, quantity 20 and unit price R125. The bot prepares a R2,500 invoice line before tax.",
    "The bot looks up PO-731 and its goods receipt in the ERP. It compares the invoice price with the order price and the billed quantity with the received quantity.",
    held
      ? "The unit price matches. Two billed cartons have no matching receipt. AP puts the invoice on hold and asks Receiving to check the delivery record."
      : "All 20 cartons are accounted for and the price matches. The case can skip exception review.",
    resolution === "disputed"
      ? "AP opens a supplier query for two cartons (R250 before tax). The invoice stays on hold until corrected evidence arrives."
      : "The bot writes one pending invoice draft for R2,500 and links INV-418, PO-731 and the receipt. Finance owns posting and payment approval.",
  ];
  function reset(q: number) {
    setRunning(false);
    setReceived(q);
    setStep(0);
    setResolution(null);
  }
  return (
    <section id="sandbox" className="wrap decision-lab" data-light="">
      <small>Worked example / Distribution · Accounts payable</small>
      <h2>Follow an invoice to the ledger</h2>
      <p>
        A supplier bills for 20 cartons. Walk the invoice through a simulated
        purchase-to-pay workflow and decide what to do if the warehouse recorded
        only 18.
      </p>
      <label>
        Warehouse receipt
        <select value={received} onChange={(e) => reset(+e.target.value)}>
          <option value={18}>Partial delivery · 18 cartons</option>
          <option value={20}>Complete delivery · 20 cartons</option>
        </select>
      </label>
      <InvoiceFlow step={step} held={held} resolution={resolution} running={running}/>
      <div className="lab-grid">
        <div className="lab-input">
          <small>Case evidence · Single invoice line</small>
          <dl className="evidence-list">
            {[
              ["Supplier invoice", "20 × R125"],
              ["Purchase order", "20 × R125"],
              ["Receipt GR-84", finalReceipt + " cartons"],
              ["Unmatched value", "R" + (20 - finalReceipt) * 125],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="lab-output" aria-live="polite">
          <small>
            {step === 3 && held
              ? "Receiving + accounts payable"
              : step === 4
                ? "Output record"
                : "Automation runbook"}{" "}
            · {step + 1}/5
          </small>
          <h3>{step===4 && resolution==="disputed" ? "Supplier query" : stages[step].name}</h3>
          <p>{evidence[step]}</p>
          {step === 4 ? (
            <>
              <strong>
                {resolution === "confirmed"
                  ? "Reviewed · receipt corrected and re-matched"
                  : resolution === "disputed"
                    ? "Exception open · no ERP draft"
                    : "Matched · no exception handoff"}
              </strong>
              <div className="actions">
                <button className="lab-run" onClick={() => reset(received)}>
                  Replay case
                </button>
                <a href="#audit">Discuss your workflow ↗</a>
              </div>
            </>
          ) : step === 3 && held ? (
            <div className="actions">
              {(["confirmed", "disputed"] as const).map((r) => (
                <button
                  className="lab-run"
                  key={r}
                  onClick={() => {
                    setResolution(r);
                    setStep(4);
                  }}
                >
                  {r === "confirmed"
                    ? "Confirm signed receipt for 2 more"
                    : "Confirm shortage"}
                </button>
              ))}
            </div>
          ) : (
            <button className="lab-run" onClick={() => setRunning(!running)}>
              {running ? "Pause simulation" : step===0 ? "Run simulation" : "Resume simulation"}
            </button>
          )}
        </div>
      </div>
      <p>
        In this example the bot handles lookup and draft entry. Only
        discrepancies need investigation. During a pilot, measure human touch
        time across both routes and count how often a reviewer intervenes.
      </p>
      <a href="https://learn.microsoft.com/en-us/dynamics365/finance/accounts-payable/accounts-payable-invoice-matching">
        Process reference · Microsoft Dynamics 365 three-way matching ↗
      </a>
    </section>
  );
}
