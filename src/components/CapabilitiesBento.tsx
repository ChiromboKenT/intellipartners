import { ArrowDownRight } from "lucide-react";

import "./workflow.css";

const services = [
  {
    name: "Automation strategy workshops and ROI analysis",
    description:
      "We sit with the people who do the work, map the handoffs and measure volumes, handling time and rework. Then we rank what to automate first.",
    deliverable:
      "A workflow map, a costed business case and a pilot with a measurable success criterion.",
    link: "Book a strategy audit",
    target: "audit",
  },
  {
    name: "Design, build and operate bots with governance",
    description:
      "We build workflows and bots that work with your existing systems. After launch, we monitor queues, investigate failures and manage changes with your process owners.",
    deliverable:
      "A running workflow, a named exception owner and a runbook for recovery and change control.",
    link: "See how we govern it",
    target: "governance",
  },
  {
    name: "AI solutions for language, documents and prediction",
    description:
      "We use natural language processing to classify incoming emails, document understanding to extract fields and machine learning to flag cases that deserve closer review.",
    deliverable:
      "Structured data, confidence thresholds and a review path for ambiguous cases.",
    link: "Try a real decision",
    target: "sandbox",
  },
];

export function CapabilitiesBento() {
  return (
    <section id="capabilities" className="wrap section" data-light="">
      <div className="services-head">
        <div>
          <small>What we do</small>
          <h2>From the first workshop to the daily run</h2>
        </div>
        <p>
          At Intellipartners, we combine AI, robotic process automation and
          intelligent workflows to take repetitive work off your team’s plate.
          One team takes responsibility for the business case, the build and the
          workflow after launch.
        </p>
      </div>
      <div className="service-ledger">
        {services.map((service, index) => (
          <article key={service.target}>
            <span aria-hidden="true">0{index + 1}</span>
            <div>
              <h3>{service.name}</h3>
              <p>{service.description}</p>
            </div>
            <div>
              <p>
                <strong>What you get</strong>
                <br />
                {service.deliverable}
              </p>
              <a href={"#" + service.target}>
                {service.link} <ArrowDownRight size={16} />
              </a>
            </div>
          </article>
        ))}
      </div>

    </section>
  );
}
