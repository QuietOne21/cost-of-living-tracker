import { useState } from "react";
import { useApi } from "./api.js";
import CategorySection from "./components/CategorySection.jsx";
import FuelSection from "./components/FuelSection.jsx";
import PricesSection from "./components/PricesSection.jsx";
import { formatPercent, formatRand, latestOf, monthLabel, shiftYears, toTimestamp, yearOnYear } from "./format.js";

const PERIODS = [
  { id: "1", label: "1 year", years: 1 },
  { id: "3", label: "3 years", years: 3 },
  { id: "5", label: "5 years", years: 5 },
  { id: "10", label: "10 years", years: 10 },
  { id: "all", label: "All data", years: null },
];

function Kpi({ label, value, note }) {
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      <div className="kpi-note muted">{note}</div>
    </div>
  );
}

export default function App() {
  const [period, setPeriod] = useState("5");
  const summary = useApi("/summary");
  const months = summary.data?.latest_month;
  const latest = months ? latestOf(...Object.values(months)) : null;
  const years = PERIODS.find((p) => p.id === period).years;
  const from = latest && years ? shiftYears(latest, years) : undefined;
  const ready = !!months;

  // Latest readings. They do not depend on the period filter.
  const cats = useApi("/categories/inflation", { from: months?.fact_cpi_index, to: months?.fact_cpi_index }, ready);
  const petrol = useApi("/fuel", { from: months && shiftYears(months.fact_fuel_price, 1) }, ready);
  const rand = useApi("/exchange-rate", { from: months && shiftYears(months.fact_exchange_rate, 1) }, ready);

  const allItems = cats.data?.find((r) => r.division_code === "ALL");
  const top = cats.data?.filter((r) => r.division_code !== "ALL").sort((a, b) => b.yoy_percent - a.yoy_percent)[0];
  const petrolNow = petrol.data?.at(-1);
  const petrolChange = yearOnYear(petrol.data, "pump_price_rand");
  const randNow = rand.data?.at(-1);
  const randChange = yearOnYear(rand.data, "rand_per_usd");
  const cpiMonth = months ? monthLabel(toTimestamp(months.fact_cpi_index)) : "";

  const checks = summary.data?.latest_quality_checks ?? {};
  const passed = checks.PASS ?? 0;
  const total = Object.values(checks).reduce((a, b) => a + b, 0);

  return (
    <>
      <header className="page-head">
        <div className="wrap">
          <h1>SA Cost of Living</h1>
          {summary.error ? (
            <p className="notice" role="alert">
              The dashboard cannot reach the API ({summary.error}). Start it with: uvicorn api.main:app --reload
            </p>
          ) : (
            <p className="fresh muted">
              {months
                ? `Latest data: consumer prices ${monthLabel(toTimestamp(months.fact_cpi_index))}, petrol ${monthLabel(toTimestamp(months.fact_fuel_price))}. `
                : "Loading. "}
              {total > 0 && `${passed} of ${total} automatic data checks passed${checks.WARN ? `, ${checks.WARN} warning` : ""}.`}
            </p>
          )}
          {allItems && top && petrolNow && (
            <p className="headline">
              Prices are rising {allItems.yoy_percent.toFixed(1)}% a year, led by {top.division.toLowerCase()} at {top.yoy_percent.toFixed(1)}%.
              Petrol costs {formatRand(petrolNow.pump_price_rand)} a litre.
            </p>
          )}
        </div>
      </header>

      <div className="filters">
        <div className="wrap filters-inner">
          <span id="period-label">Period</span>
          <div role="group" aria-labelledby="period-label" className="seg">
            {PERIODS.map((p) => (
              <button key={p.id} type="button" aria-pressed={p.id === period} onClick={() => setPeriod(p.id)}>{p.label}</button>
            ))}
          </div>
          <span className="muted small">Applies to every chart below.</span>
        </div>
      </div>

      <main className="wrap">
        <div className="kpis">
          <Kpi
            label="Inflation, all items (approximate)"
            value={allItems ? formatPercent(allItems.yoy_percent) : "…"}
            note={`A year to ${cpiMonth}`}
          />
          <Kpi
            label="Petrol 95 per litre"
            value={petrolNow ? formatRand(petrolNow.pump_price_rand) : "…"}
            note={petrolChange == null ? "" : `${formatPercent(petrolChange)} on a year ago`}
          />
          <Kpi
            label="Rand per US dollar"
            value={randNow ? formatRand(randNow.rand_per_usd) : "…"}
            note={randChange == null ? "" : `${formatPercent(randChange)} on a year ago`}
          />
        </div>

        <PricesSection from={from} enabled={ready} />
        <FuelSection from={from} enabled={ready} />
        <CategorySection latest={cats.data} latestMonth={months?.fact_cpi_index} from={from} enabled={ready} />
      </main>

      <footer className="page-foot">
        <div className="wrap">
          <p>
            Sources: <a href="https://www.statssa.gov.za">Statistics South Africa</a> (consumer prices and average prices),{" "}
            <a href="https://www.resbank.co.za">South African Reserve Bank</a> (exchange rate) and{" "}
            <a href="https://theoutlier.co.za">The Outlier</a> (petrol price history).
          </p>
          <p className="muted">
            A Python pipeline loads the files into PostgreSQL every month, a FastAPI service serves them and this page draws them.
            Source code: <a href="https://github.com/QuietOne21/cost-of-living-tracker">github.com/QuietOne21/cost-of-living-tracker</a>
          </p>
        </div>
      </footer>
    </>
  );
}
