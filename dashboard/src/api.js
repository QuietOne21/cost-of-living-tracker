import { useEffect, useState } from "react";

export const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

/** Builds a query string; arrays repeat the key, empty values are skipped. */
function query(params = {}) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    (Array.isArray(value) ? value : [value]).forEach((v) => search.append(key, v));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const apiUrl = (path, params) => `${API_URL}${path}${query(params)}`;

/**
 * Fetches JSON. While a new request is loading the previous data stays in place,
 * so charts keep their frame instead of flashing empty.
 */
export function useApi(path, params, enabled = true) {
  const url = apiUrl(path, params);
  const [state, setState] = useState({ data: null, loading: enabled, error: null });

  useEffect(() => {
    if (!enabled) return undefined;
    let cancelled = false;
    setState((s) => ({ ...s, loading: true, error: null }));
    fetch(url)
      .then((response) => {
        if (!response.ok) throw new Error(`The API answered ${response.status}`);
        return response.json();
      })
      .then((data) => !cancelled && setState({ data, loading: false, error: null }))
      .catch((error) => !cancelled && setState((s) => ({ ...s, loading: false, error: error.message })));
    return () => {
      cancelled = true;
    };
  }, [url, enabled]);

  return state;
}
