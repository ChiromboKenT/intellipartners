import { useState } from "react";
import type { FormEvent } from "react";
import { ArrowUpRight, Check, LoaderCircle } from "lucide-react";
import { submitAuditRequest } from "../lib/api";
const workflows = ["Finance & AP", "Customer Onboarding / KYC", "Operations & Logistics", "IT & Service Desk"];
export function AuditContactSection() {
  const [errors, setErrors] = useState<Record<string, string>>({}),
    [busy, setBusy] = useState(false),
    [ref, setRef] = useState(""),
    [failure, setFailure] = useState(""),
    [summary, setSummary] = useState("");
  const [workflow, setWorkflow] = useState(""),
    [volume, setVolume] = useState("");
  const fields = [
    ["fullName", "Full name"],
    ["workEmail", "Work email"],
    ["company", "Company / Organization"],
    ["roleTitle", "Role / Title"],
  ];
  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = new FormData(e.currentTarget),
      get = (k: string) => String(form.get(k) ?? "").trim(),
      issues: Record<string, string> = {};
    for (const k of ["fullName", "workEmail", "company", "message"])
      if (!get(k)) issues[k] = "Please complete this field.";
    if (
      get("workEmail") &&
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(get("workEmail"))
    )
      issues.workEmail = "Enter a valid work email address.";
    setErrors(issues);
    if (Object.keys(issues).length) {
      (
        e.currentTarget.elements.namedItem(
          Object.keys(issues)[0],
        ) as HTMLElement
      )?.focus();
      return;
    }
    const payload = {
      fullName: get("fullName"),
      workEmail: get("workEmail"),
      company: get("company"),
      roleTitle: get("roleTitle"),
      workflowType: get("workflowType"),
      monthlyVolume: get("monthlyVolume"),
      message: get("message"),
      websiteUrl: get("website_url"),
    };
    setSummary(
      [
        payload.fullName,
        payload.workEmail,
        payload.company,
        payload.roleTitle,
        payload.workflowType,
        payload.monthlyVolume,
        payload.message,
      ]
        .filter(Boolean)
        .join("\n"),
    );
    setBusy(true);
    setFailure("");
    const result = await submitAuditRequest(payload);
    setBusy(false);
    if (result.ok && result.referenceCode) setRef(result.referenceCode);
    else setFailure(result.error || "We could not confirm receipt.");
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([ref + "\n" + summary], { type: "text/plain" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = ref + ".txt";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section id="audit" data-light="" className="section wrap split">
      <div>
        <small>Architecture &amp; automation audit</small>
        <h2>Book an architecture audit</h2>
        <p>
          Spend 45 minutes with our team to scope your highest-value workflow.
          Expect a response within 4 business hours.
        </p>
        <ul>
          {[
            "Review the current process and exception paths",
            "Estimate savings and integration effort",
            "Agree a practical first automation milestone",
          ].map((v) => (
            <li key={v}>
              <Check size={16} />
              {v}
            </li>
          ))}
        </ul>
        <a href="mailto:info@intellipartners.co.za">
          info@intellipartners.co.za ↗
        </a>
      </div>
      {ref ? (
        <div className="panel" role="status">
          <small>Audit request received</small>
          <h3>Thank you for your request.</h3>
          <p>
            Reference <b>{ref}</b>
          </p>
          <button className="cta" onClick={download}>
            Download request summary
          </button>
        </div>
      ) : (
        <form className="panel" onSubmit={send} noValidate>
          <fieldset disabled={busy}>
            <legend>Architecture audit request</legend>
            <div className="inputs">
              {fields.map(([k, n]) => (
                <label key={k}>
                  {n}
                  {k !== "roleTitle" ? " *" : ""}
                  <input
                    name={k}
                    type={k === "workEmail" ? "email" : "text"}
                    required={k !== "roleTitle"}
                    maxLength={k === "workEmail" || k === "company" ? 160 : 120}
                    aria-invalid={!!errors[k]}
                    aria-describedby={errors[k] ? k + "Error" : undefined}
                  />
                  {errors[k] && <span id={k + "Error"}>{errors[k]}</span>}
                </label>
              ))}
              <label>
                Primary workflow
                <select
                  name="workflowType"
                  value={
                    workflow || "General Automation"
                  }
                  onChange={(e) => setWorkflow(e.target.value)}
                >
                  {["General Automation", ...workflows].map((w) => (
                    <option key={w}>{w}</option>
                  ))}
                </select>
              </label>
              <label>
                Estimated monthly volume
                <input
                  type="number"
                  min="0"
                  name="monthlyVolume"
                  value={volume}
                  onChange={(e) => setVolume(e.target.value)}
                />
              </label>
            </div>
            <label>
              Project context *
              <textarea
                name="message"
                rows={4}
                required
                maxLength={5000}
                aria-invalid={!!errors.message}
                aria-describedby={errors.message ? "messageError" : undefined}
              />
              {errors.message && (
                <span id="messageError">{errors.message}</span>
              )}
            </label>
            <input
              className="trap"
              aria-hidden="true"
              name="website_url"
              autoComplete="off"
              tabIndex={-1}
            />
            {failure && (
              <p role="alert">
                {failure}{" "}
                <a
                  href={
                    "mailto:info@intellipartners.co.za?subject=Architecture%20audit%20request&body=" +
                    encodeURIComponent(summary)
                  }
                >
                  Email this request ↗
                </a>
              </p>
            )}
            <button className="cta" disabled={busy}>
              {busy ? (
                <>
                  <LoaderCircle className="spin" size={16} /> Sending request
                </>
              ) : (
                <>
                  Request my audit <ArrowUpRight size={16} />
                </>
              )}
            </button>
          </fieldset>
        </form>
      )}
    </section>
  );
}
