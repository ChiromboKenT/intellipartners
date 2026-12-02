import { InvoiceRun } from "./components/InvoiceRun";
import { Navbar } from "./components/Navbar";
import { HeroSection } from "./components/HeroSection";
import { CapabilitiesBento } from "./components/CapabilitiesBento";
import { MethodologyTimeline } from "./components/MethodologyTimeline";
import { AuditContactSection } from "./components/AuditContactSection";
import { Footer } from "./components/Footer";
import { GovernanceSection } from "./components/GovernanceSection";
export default function App() {
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <Navbar />
      <main id="main">
        <HeroSection />
        <CapabilitiesBento />
        <InvoiceRun />
        <MethodologyTimeline />
        <GovernanceSection />
        <AuditContactSection />
      </main>
      <Footer />
    </>
  );
}
