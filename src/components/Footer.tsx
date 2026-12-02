import { Brand } from "./Navbar";
import { links } from "../lib/navigation";
export function Footer() {
  return (
    <footer>
      <div className="wrap">
        <div className="footergrid">
          <div>
            <Brand />
            <p>Enterprise AI and workflow engineering in South Africa.</p>
          </div>
          <div>
            <small>Capabilities</small>
            <a href="#sandbox">Document understanding</a>
            <a href="#capabilities">Managed RPA</a>
          </div>
          <div>
            <small>Governance &amp; compliance</small>
            <p>
              Define who can act, what gets recorded and when a person takes over.
            </p>
            <a href="#governance">Read our governance approach</a>
          </div>
          <div>
            <small>Explore</small>
            {links.slice(2, 4).map(([n, id]) => (
              <a key={id} href={"#" + id}>
                {n}
              </a>
            ))}
            <a href="#audit">Book an audit</a>
          </div>
        </div>
        <div className="copyright">
          © 2026 INTELLIPARTNERS (PTY) LTD. ALL RIGHTS RESERVED.
        </div>
      </div>
    </footer>
  );
}
