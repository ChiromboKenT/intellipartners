import { FileText, PackageCheck, ReceiptText } from "lucide-react";
export function HeroPipeline() {
  return (
    <aside className="console">
      <div className="consolehead">
        <span>Inside an AP workflow</span>
        <small>Sample case</small>
      </div>
      <div className="case-sheet">
        <small>Supplier invoice / INV-418</small>
        <h3>
          Twenty cartons billed.
          <br />
          Eighteen booked in.
        </h3>
        <dl>
          {[
            [FileText, "Purchase order", "20 cartons"],
            [ReceiptText, "Supplier invoice", "R2,500"],
            [PackageCheck, "Goods receipt", "18 cartons"],
          ].map(([Icon, name, value]) => {
            const Symbol = Icon as typeof FileText;
            return (
              <div key={String(name)}>
                <dt>
                  <Symbol size={16} /> {String(name)}
                </dt>
                <dd>{String(value)}</dd>
              </div>
            );
          })}
        </dl>
        <a href="#sandbox">Trace the missing two cartons →</a>
      </div>
    </aside>
  );
}
