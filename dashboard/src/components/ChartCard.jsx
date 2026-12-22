import { useState } from "react";
import DataTable from "./DataTable.jsx";

/** A titled chart with a table view and a CSV export link. */
export default function ChartCard({ title, description, exportUrl, loading, error, table, children }) {
  const [showTable, setShowTable] = useState(false);
  return (
    <figure className="chart">
      <div className="chart-head">
        <div>
          <h3>{title}</h3>
          {description && <p className="muted">{description}</p>}
        </div>
        <div className="chart-actions">
          {table && (
            <button type="button" className="link-button" aria-pressed={showTable} onClick={() => setShowTable(!showTable)}>
              {showTable ? "Hide table" : "Show table"}
            </button>
          )}
          {exportUrl && (
            <a className="link-button" href={exportUrl} download>Export CSV</a>
          )}
        </div>
      </div>
      {error ? (
        <p className="notice" role="alert">
          Could not load this chart. {error}. Check that the API is running: uvicorn api.main:app --reload
        </p>
      ) : (
        <div className={loading ? "chart-body is-loading" : "chart-body"} aria-busy={loading}>{children}</div>
      )}
      {showTable && table && <DataTable {...table} />}
    </figure>
  );
}
