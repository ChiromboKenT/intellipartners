import {
  ArrowUpRight,
  ClipboardCheck,
  Fingerprint,
  GitPullRequest,
  LifeBuoy,
} from "lucide-react";

const controls = [
  {
    title: "Who can act",
    icon: Fingerprint,
    detail:
      "Give the bot a dedicated identity and permission to perform named actions. Keep payment approvals, onboarding sign-off and policy overrides with the authorised team.",
    evidence: "Access register and approval matrix",
  },
  {
    title: "Why it acted",
    icon: ClipboardCheck,
    detail:
      "Record where the data came from, which rule ran, who approved the exception and what changed in the system of record.",
    evidence: "Decision record with a shared case reference",
  },
  {
    title: "How changes ship",
    icon: GitPullRequest,
    detail:
      "Version rules, models and prompts. Test changes on representative cases, secure process-owner sign-off and keep a rollback path.",
    evidence: "Test results, release approval and rollback steps",
  },
  {
    title: "What happens when it fails",
    icon: LifeBuoy,
    detail:
      "Retry transient failures within agreed limits. Route unresolved cases to a named queue and check whether a write already succeeded before replaying it.",
    evidence: "Exception queue, reconciliation and recovery runbook",
  },
];

export function GovernanceSection() {
  return (
    <section id="governance" className="governance">
      <div className="wrap governance-grid">
        <div>
          <small>Governance in operation</small>
          <h2>Know what ran, why it ran and who can stop it.</h2>
          <p>
            We agree which decisions the workflow can make, what data it can use
            and when a person must take over. We map access, retention and
            incident responsibilities against your POPIA obligations and
            internal policies.
          </p>
          <a href="#audit">
            Scope the controls in your audit <ArrowUpRight size={17} />
          </a>
        </div>
        <div className="control-register">
          {controls.map(({ title, icon: Icon, detail, evidence }) => (
            <article key={title}>
              <Icon size={20} aria-hidden="true" />
              <div>
                <h3>{title}</h3>
                <p>{detail}</p>
                <small>{evidence}</small>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
