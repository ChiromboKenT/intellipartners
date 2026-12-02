import { useEffect, useState } from "react";
import { ArrowUpRight, Menu, X } from "lucide-react";

import { links } from "../lib/navigation";
export function Brand() {
  return (
    <a className="brand" href="#top">
      <img src="/favicon.svg" width="32" height="32" alt="" />
      Intellipartners
    </a>
  );
}
export function Navbar() {
  const [open, setOpen] = useState(false);
  const [light, setLight] = useState(false);
  useEffect(() => {
    const check = () =>
      setLight(
        Boolean(
          document
            .elementFromPoint(window.innerWidth / 2, 82)
            ?.closest("[data-light]"),
        ),
      );
    check();
    window.addEventListener("scroll", check, { passive: true });
    return () => window.removeEventListener("scroll", check);
  }, []);
  return (
    <header className={light ? "lightnav" : ""}>
      <div className="wrap nav">
        <Brand />
        <nav
          aria-label="Main navigation"
          id="navigation"
          className={open ? "open" : ""}
        >
          {links.map(([name, id]) => (
            <a onClick={() => setOpen(false)} key={id} href={"#" + id}>
              {name}
            </a>
          ))}
        </nav>
        <a className="cta navcta" href="#audit">
          Book Architecture Audit <ArrowUpRight size={15} />
        </a>
        <button
          className="menubtn"
          aria-controls="navigation"
          aria-expanded={open}
          aria-label="Toggle navigation"
          onClick={() => setOpen(!open)}
        >
          {open ? <X /> : <Menu />}
        </button>
      </div>
    </header>
  );
}
