import {
  CartesianGrid, Line, LineChart, ReferenceArea, ReferenceDot, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { monthLabel, monthTick, timeTicks } from "../format.js";

function ChartTooltip({ active, payload, label, series, format }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="tooltip">
      <div className="tooltip-title">{monthLabel(label)}</div>
      {series.map((s) => {
        const point = payload.find((p) => p.dataKey === s.key);
        return (
          <div className="tooltip-row" key={s.key}>
            <span className="key" style={{ background: s.color }} aria-hidden="true" />
            <strong>{point?.value == null ? "no data" : format(point.value)}</strong>
            <span className="muted">{s.name}</span>
          </div>
        );
      })}
    </div>
  );
}

/** Round tick values (steps of 1, 2, 5 or 10 times a power of ten) that cover the data. */
function niceAxis(values, includeZero) {
  const nums = values.filter((v) => typeof v === "number" && Number.isFinite(v));
  if (!nums.length) return { domain: ["auto", "auto"], ticks: undefined };
  let min = Math.min(...nums);
  let max = Math.max(...nums);
  if (includeZero) { min = Math.min(min, 0); max = Math.max(max, 0); }
  const raw = ((max - min) || Math.abs(max) || 1) / 4;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * magnitude).find((v) => v >= raw);
  const low = Math.floor(min / step) * step;
  const high = Math.ceil(max / step) * step;
  const ticks = [];
  for (let v = low; v <= high + step / 2; v += step) ticks.push(+v.toFixed(10));
  return { domain: [low, high], ticks };
}

/**
 * One time axis, one value axis. With two or more series a legend names them;
 * a single series is named by the chart title instead.
 */
export default function LineSeriesChart({
  data, series, yTick, format, height = 300, zeroLine = false, shade, label, labelLast = true,
}) {
  const first = series[0];
  const lastPoint = [...data].reverse().find((d) => d[first.key] != null);
  const xTicks = data.length > 1 ? timeTicks(data[0].t, data.at(-1).t) : undefined;
  const axis = niceAxis(data.flatMap((d) => series.map((s) => d[s.key])), zeroLine);
  return (
    <div role="img" aria-label={label}>
      {series.length > 1 && (
        <ul className="legend">
          {series.map((s) => (
            <li key={s.key}><span className="key" style={{ background: s.color }} aria-hidden="true" />{s.name}</li>
          ))}
        </ul>
      )}
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 12, right: 64, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis
            dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]}
            tickFormatter={monthTick} ticks={xTicks} tickLine={false} tickMargin={8} stroke="var(--axis)"
            tick={{ fill: "var(--text-2)", fontSize: 12 }}
          />
          <YAxis
            tickFormatter={yTick} tickLine={false} axisLine={false} width={52}
            tick={{ fill: "var(--text-2)", fontSize: 12 }} domain={axis.domain} ticks={axis.ticks} interval={0}
          />
          {shade && (
            <ReferenceArea x1={shade.from} x2={shade.to} fill="var(--shade)" fillOpacity={1} stroke="none" ifOverflow="hidden" />
          )}
          {zeroLine && <ReferenceLine y={0} stroke="var(--axis)" />}
          <Tooltip
            cursor={{ stroke: "var(--text-2)", strokeWidth: 1 }}
            content={<ChartTooltip series={series} format={format} />}
            isAnimationActive={false}
          />
          {series.map((s) => (
            <Line
              key={s.key} dataKey={s.key} name={s.name} type="linear" stroke={s.color}
              strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false}
              activeDot={{ r: 4, stroke: "var(--surface)", strokeWidth: 2 }}
            />
          ))}
          {labelLast && lastPoint && (
            <ReferenceDot
              x={lastPoint.t} y={lastPoint[first.key]} r={4} fill={first.color}
              stroke="var(--surface)" strokeWidth={2} ifOverflow="visible"
              label={{ value: format(lastPoint[first.key]), position: "right", fill: "var(--text)", fontSize: 12, fontWeight: 600, offset: 8 }}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
