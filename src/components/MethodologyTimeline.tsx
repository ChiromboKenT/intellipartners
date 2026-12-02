const phases = [
  [
    "Weeks 1–2",
    "Audit & process mining",
    "Quantify bottlenecks, score feasibility and agree a fixed-scope ROI business case.",
  ],
  [
    "Weeks 2–3",
    "Deterministic architecture",
    "Map POPIA requirements, design exception handling and specify API and RPA boundaries.",
  ],
  [
    "Weeks 4–6",
    "Build, train & shadow-test",
    "Run in parallel with production and calibrate exceptions with human reviewers.",
  ],
  [
    "Ongoing",
    "Governed scale & telemetry",
    "Cut over to production, monitor SLAs and refine workflows with operational data.",
  ],
];
export function MethodologyTimeline() {
  return (
    <section id="methodology" data-light="" className="section wrap">
      <small>[ 02 // Execution methodology ]</small>
      <h2>From audit to operation</h2>
      <div className="phases">
        {phases.map(([time, title, body], i) => (
          <article key={title}>
            <small>
              0{i + 1} / {time}
            </small>
            <h3>{title}</h3>
            <p>{body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
