import { useEffect, useMemo, useState } from "react";
import { apiUrl, useApi } from "../api.js";
import { formatPercent, formatRand, monthLabel, pickUnit, toSeries, toTimestamp, yearOnYear } from "../format.js";
import ChartCard from "./ChartCard.jsx";
import LineSeriesChart from "./LineSeriesChart.jsx";
import ProductPicker, { QUICK_PICKS } from "./ProductPicker.jsx";

export default function PricesSection({ from, enabled }) {
  const [product, setProduct] = useState(QUICK_PICKS[0]);
  const [provinceCode, setProvinceCode] = useState(0);
  const [chosenUnit, setChosenUnit] = useState(null);

  const provinces = useApi("/provinces");
  const prices = useApi("/prices", { product_code: product.code, province_code: provinceCode, from }, enabled);

  useEffect(() => setChosenUnit(null), [product.code, provinceCode]);

  const rows = prices.data ?? [];
  const units = useMemo(() => {
    const seen = new Map();
    rows.forEach((r) => seen.set(r.unit_code, r.unit_label));
    return [...seen.entries()].map(([code, label]) => ({ code, label }));
  }, [rows]);
  const unit = pickUnit(rows, chosenUnit);
  const unitRows = rows.filter((r) => r.unit_code === unit);
  const unitLabel = units.find((u) => u.code === unit)?.label ?? "";
  const provinceName = provinces.data?.find((p) => p.province_code === provinceCode)?.name ?? "All urban areas";

  const data = useMemo(() => toSeries(unitRows, ["price_rand"]), [unitRows]);
  const last = unitRows.at(-1);
  const change = yearOnYear(unitRows, "price_rand");
  const first = unitRows[0];

  return (
    <section aria-labelledby="prices-title">
      <h2 id="prices-title">Everyday prices</h2>
      <p className="lede">
        Average shelf prices in rand, not index numbers. Pick an item to see what it cost, month by month.
      </p>

      <div className="controls">
        <ProductPicker value={product} onChange={setProduct} />
        <div>
          <label htmlFor="province">Where</label>
          <select id="province" value={provinceCode} onChange={(e) => setProvinceCode(+e.target.value)}>
            {(provinces.data ?? [{ province_code: 0, name: "All urban areas" }]).map((p) => (
              <option key={p.province_code} value={p.province_code}>{p.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="unit">Pack size</label>
          <select id="unit" value={unit ?? ""} onChange={(e) => setChosenUnit(e.target.value)} disabled={units.length < 2}>
            {units.length === 0 && <option value="">-</option>}
            {units.map((u) => <option key={u.code} value={u.code}>{u.label}</option>)}
          </select>
        </div>
      </div>

      <div className="quick" role="group" aria-label="Common items">
        {QUICK_PICKS.map((p) => (
          <button key={p.code} type="button" className="chip" aria-pressed={p.code === product.code} onClick={() => setProduct(p)}>
            {p.name.replace(" - fresh", "").replace(" - Fresh", "").replace(" (cooking oil)", "").replace("Sunflower-seed oil", "Cooking oil")}
          </button>
        ))}
      </div>

      {last && (
        <p className="readout">
          {product.name}, {unitLabel.toLowerCase()}, now costs <strong>{formatRand(last.price_rand)}</strong>
          {change != null && <>, {change >= 0 ? "up" : "down"} {Math.abs(change).toFixed(1)}% on a year ago</>}
          <span className="muted"> ({monthLabel(toTimestamp(last.month))}, {provinceName.toLowerCase()})</span>.
        </p>
      )}

      <ChartCard
        title={`${product.name}, ${unitLabel}`}
        description={`Average price in rand, ${provinceName.toLowerCase()}. Source: Stats SA.`}
        loading={prices.loading} error={prices.error}
        exportUrl={apiUrl("/export/prices.csv", { product_code: product.code, province_code: provinceCode, unit_code: unit, from })}
        table={{
          caption: `${product.name} price by month`,
          columns: [
            { key: "month", label: "Month" },
            { key: "price_rand", label: "Price", format: formatRand, numeric: true },
          ],
          rows: data.filter((d) => d.price_rand != null),
        }}
      >
        {data.length > 0 ? (
          <LineSeriesChart
            data={data}
            series={[{ key: "price_rand", name: `${product.name} price`, color: "var(--series-1)" }]}
            yTick={(v) => `R${v}`} format={formatRand}
            label={`Line chart of the ${product.name} price, from ${formatRand(first?.price_rand)} in ${monthLabel(toTimestamp(first?.month ?? "2017-01-01"))} to ${formatRand(last?.price_rand)} in ${monthLabel(toTimestamp(last?.month ?? "2017-01-01"))}`}
          />
        ) : (
          !prices.loading && <p className="notice">No prices for this item in {provinceName.toLowerCase()} in this period. Try another area or a longer period.</p>
        )}
      </ChartCard>
    </section>
  );
}
