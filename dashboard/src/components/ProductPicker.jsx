import { useEffect, useId, useState } from "react";
import { useApi } from "../api.js";

// Everyday items people recognise. Codes are Stats SA 8-digit product codes.
export const QUICK_PICKS = [
  { code: "01113102", name: "Brown bread" },
  { code: "01113101", name: "White bread" },
  { code: "01141101", name: "Full cream milk - fresh" },
  { code: "01148101", name: "Eggs" },
  { code: "01112601", name: "Maize meal" },
  { code: "01151101", name: "Sunflower-seed oil (cooking oil)" },
  { code: "01122401", name: "Whole Chicken - Fresh" },
  { code: "01175101", name: "Potatoes - fresh" },
];

/** A search box for the 190+ items that have average prices. */
export default function ProductPicker({ value, onChange }) {
  const listId = useId();
  const [text, setText] = useState(value.name);
  const [term, setTerm] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);

  useEffect(() => setText(value.name), [value.code, value.name]);
  useEffect(() => {
    const timer = setTimeout(() => setTerm(text.trim()), 200);
    return () => clearTimeout(timer);
  }, [text]);

  const searching = term.length >= 2 && term !== value.name;
  const { data } = useApi("/products", { search: term, limit: 40 }, searching);
  const results = searching ? (data ?? []).filter((p) => p.has_prices).slice(0, 10) : [];

  const choose = (product) => {
    onChange({ code: product.product_code ?? product.code, name: product.name });
    setOpen(false);
  };

  const onKeyDown = (event) => {
    if (event.key === "ArrowDown") { event.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, results.length - 1)); }
    else if (event.key === "ArrowUp") { event.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (event.key === "Enter" && open && results[active]) { event.preventDefault(); choose(results[active]); }
    else if (event.key === "Escape") { setOpen(false); setText(value.name); }
  };

  return (
    <div className="picker">
      <label htmlFor={`${listId}-input`}>Item</label>
      <input
        id={`${listId}-input`} type="search" value={text} autoComplete="off" role="combobox"
        aria-expanded={open && results.length > 0} aria-controls={listId} aria-autocomplete="list"
        placeholder="Search, for example milk"
        onChange={(e) => { setText(e.target.value); setOpen(true); setActive(0); }}
        onFocus={(e) => e.target.select()} onKeyDown={onKeyDown}
        onBlur={() => { setOpen(false); setText(value.name); }}
      />
      {open && results.length > 0 && (
        <ul id={listId} role="listbox" className="picker-list">
          {results.map((p, i) => (
            <li
              key={p.product_code} role="option" aria-selected={i === active}
              className={i === active ? "active" : undefined}
              onMouseDown={(e) => { e.preventDefault(); choose(p); }}
            >
              {p.name}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
