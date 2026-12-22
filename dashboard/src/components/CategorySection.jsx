import { useMemo, useState } from "react";
import { apiUrl, useApi } from "../api.js";
import { formatPercent, monthLabel, toSeries, toTimestamp } from "../format.js";
import CategoryBars from "./CategoryBars.jsx";
import ChartCard from "./ChartCard.jsx";
import LineSeriesChart from "./LineSeriesChart.jsx";

export default function CategorySection({ latest, latestMonth, from, enabled }) {
  const [selected, setSelected] = useState(null);
  const bars = (latest ?? []).filter((r) => r.division_code !== "ALL");
  const allItems = (latest ?? []).find((r) => r.division_code === "ALL");
  const top = [...bars].sort((a, b) => b.yoy_percent - a.yoy_percent)[0];
  const code = selected ?? top?.division_code;
  const chosen = bars.find((r) => r.division_code === code);

  const codes = code && code !== "ALL" ? [code, "ALL"] : ["ALL"];
  const history = useApi("/categories/inflation", { division: codes, from }, enabled && !!code);
  const rows = history.data ?? [];

  const { data, partial, tableRows } = useMemo(() => {
    const pick = (c) => rows.filter((r) => r.division_code === c);
    const own = toSeries(pick(code), ["yoy_percent"]).map((d) => ({ ...d, sel: d.yoy_percent }));
    const all = new Map(toSeries(pick("ALL"), ["yoy_percent"]).map((d) => [d.t, d.yoy_percent]));
    const merged = own.map(({ yoy_percent, ...d }) => ({ ...d, all: all.get(d.t) ?? null }));
    const incomplete = pick(code).filter((r) => r.coverage_percent < 100);
    return {
      data: merged.filter((d) => d.sel != null || d.all != null),
      partial: incomplete.length
        ? {
            from: toTimestamp(incomplete[0].month), to: toTimestamp(incomplete.at(-1).month),
            low: Math.min(...incomplete.map((r) => r.coverage_percent)),
            high: Math.max(...incomplete.map((r) => r.coverage_percent)),
          }
        : null,
      tableRows: merged.filter((d) => d.sel != null),
    };
  }, [rows, code]);

  const series = code === "ALL"
    ? [{ key: "sel", name: "All items (approximate)", color: "var(--series-1)" }]
    : [
        { key: "sel", name: chosen?.division ?? "Category", color: "var(--series-1)" },
        { key: "all", name: "All items (approximate)", color: "var(--muted-line)" },
      ];

  return (
    <section aria-labelledby="cat-title">
      <h2 id="cat-title">What is getting dearer</h2>
      <p className="lede">
        Year-on-year inflation by category{latestMonth ? ` for ${monthLabel(toTimestamp(latestMonth))}` : ""}.
        Choose a category to see how it has moved. These rates are worked out here from Stats SA product
        indices, weighted by each product&rsquo;s share of household spending, so treat them as close estimates, not official figures.
      </p>
      <div className="pair pair-bars">
        <div>
          {latest ? <CategoryBars rows={bars} allItems={allItems} selected={code} onSelect={setSelected} /> : <p className="notice">Loading categories.</p>}
        </div>
        <ChartCard
          title={chosen ? `${chosen.division}, year-on-year` : "Year-on-year inflation"}
          description="Percent change on the same month a year earlier."
          loading={history.loading} error={history.error}
          exportUrl={apiUrl("/export/category-inflation.csv", { division: codes, from })}
          table={{
            caption: "Year-on-year inflation by month",
            columns: [
              { key: "month", label: "Month" },
              { key: "sel", label: chosen?.division ?? "Category", format: formatPercent, numeric: true },
              ...(code === "ALL" ? [] : [{ key: "all", label: "All items", format: formatPercent, numeric: true }]),
            ],
            rows: tableRows,
          }}
        >
          <LineSeriesChart
            data={data} series={series} height={300} zeroLine labelLast
            yTick={(v) => `${v}%`} format={formatPercent}
            shade={partial ? { from: partial.from, to: partial.to } : undefined}
            label={`Line chart of year-on-year inflation for ${chosen?.division ?? "all items"}`}
          />
          {partial && (
            <p className="muted small">
              Shaded months are less reliable: before December 2024 only {Math.round(partial.low) === Math.round(partial.high) ? `${Math.round(partial.low)}%` : `${Math.round(partial.low)}% to ${Math.round(partial.high)}%`} of
              this category&rsquo;s products have history in Stats SA&rsquo;s file.
            </p>
          )}
        </ChartCard>
      </div>
    </section>
  );
}
