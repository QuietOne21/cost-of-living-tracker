import { useMemo } from "react";
import { apiUrl, useApi } from "../api.js";
import { formatRand, monthLabel, toSeries, toTimestamp } from "../format.js";
import ChartCard from "./ChartCard.jsx";
import LineSeriesChart from "./LineSeriesChart.jsx";

export default function FuelSection({ from, enabled }) {
  const fuel = useApi("/fuel", { from }, enabled);
  const fx = useApi("/exchange-rate", { from }, enabled);
  const fuelData = useMemo(() => toSeries(fuel.data, ["pump_price_rand"]), [fuel.data]);
  const fxData = useMemo(() => toSeries(fx.data, ["rand_per_usd"]), [fx.data]);

  const describe = (rows, key, what, fmt) =>
    rows?.length
      ? `Line chart of ${what}, from ${fmt(rows[0][key])} in ${monthLabel(toTimestamp(rows[0].month))} to ${fmt(rows.at(-1)[key])} in ${monthLabel(toTimestamp(rows.at(-1).month))}`
      : what;

  return (
    <section aria-labelledby="fuel-title">
      <h2 id="fuel-title">Petrol and the rand</h2>
      <p className="lede">
        Petrol is priced in dollars, so the rand matters. The two charts share the same period but not the same scale.
      </p>
      <div className="pair">
        <ChartCard
          title="Petrol 95 at the pump"
          description="Rand per litre, inland. Source: The Outlier."
          loading={fuel.loading} error={fuel.error} exportUrl={apiUrl("/export/fuel.csv", { from })}
          table={{
            caption: "Petrol pump price by month",
            columns: [
              { key: "month", label: "Month" },
              { key: "pump_price_rand", label: "Rand per litre", format: formatRand, numeric: true },
            ],
            rows: fuelData.filter((d) => d.pump_price_rand != null),
          }}
        >
          <LineSeriesChart
            data={fuelData} series={[{ key: "pump_price_rand", name: "Petrol price", color: "var(--series-2)" }]}
            yTick={(v) => `R${v}`} format={formatRand}
            label={describe(fuel.data, "pump_price_rand", "the petrol pump price", formatRand)}
          />
        </ChartCard>
        <ChartCard
          title="Rand per US dollar"
          description="Monthly rate. Source: South African Reserve Bank."
          loading={fx.loading} error={fx.error} exportUrl={apiUrl("/export/exchange-rate.csv", { from })}
          table={{
            caption: "Rand per US dollar by month",
            columns: [
              { key: "month", label: "Month" },
              { key: "rand_per_usd", label: "Rand per dollar", format: formatRand, numeric: true },
            ],
            rows: fxData.filter((d) => d.rand_per_usd != null),
          }}
        >
          <LineSeriesChart
            data={fxData} series={[{ key: "rand_per_usd", name: "Rand per dollar", color: "var(--series-7)" }]}
            yTick={(v) => `R${v}`} format={formatRand}
            label={describe(fx.data, "rand_per_usd", "the rand per US dollar", formatRand)}
          />
        </ChartCard>
      </div>
    </section>
  );
}
