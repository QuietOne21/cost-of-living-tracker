import { formatPercent } from "../format.js";

/**
 * Ranked bars of year-on-year inflation. Plain HTML buttons, so each bar can be
 * reached with the keyboard. One colour: the chosen category is blue, the rest are grey.
 */
export default function CategoryBars({ rows, allItems, selected, onSelect }) {
  const values = rows.map((r) => r.yoy_percent).concat(allItems?.yoy_percent ?? 0, 0);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const at = (v) => ((v - min) / span) * 100; // position along the track, in %
  const sorted = [...rows].sort((a, b) => b.yoy_percent - a.yoy_percent);

  return (
    <ul className="bars" aria-label="Year-on-year inflation by category, highest first">
      {sorted.map((r) => {
        const isSelected = r.division_code === selected;
        const left = at(Math.min(0, r.yoy_percent));
        const width = Math.max(at(Math.max(0, r.yoy_percent)) - at(Math.min(0, r.yoy_percent)), 0.6);
        return (
          <li key={r.division_code}>
            <button
              type="button" className={isSelected ? "bar-row selected" : "bar-row"}
              aria-pressed={isSelected} onClick={() => onSelect(r.division_code)}
              title={`${r.division}: ${formatPercent(r.yoy_percent)} a year. About ${r.weight_percent}% of a typical budget.`}
            >
              <span className="bar-label">
                {r.division}
                <span className="muted">{r.weight_percent}% of spending</span>
              </span>
              <span className="bar-track">
                <span className="bar-zero" style={{ left: `${at(0)}%` }} />
                {allItems && <span className="bar-ref" style={{ left: `${at(allItems.yoy_percent)}%` }} />}
                <span className={r.yoy_percent < 0 ? "bar-fill neg" : "bar-fill"} style={{ left: `${left}%`, width: `${width}%` }} />
              </span>
              <span className="bar-value">{formatPercent(r.yoy_percent)}</span>
            </button>
          </li>
        );
      })}
      {allItems && (
        <li className="bar-note muted">
          The thin line marks all items: {formatPercent(allItems.yoy_percent)}
        </li>
      )}
    </ul>
  );
}
