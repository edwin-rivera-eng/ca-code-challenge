import { useCallback, useEffect, useMemo, useState } from "react";

/**
 * BrandList — production-shaped listing UI over GET /api/brands/.
 *
 * State lives in the component and is mirrored to the URL query string
 * (industry, ordering, page) so filters survive refresh / share.
 *
 * Styling: plain CSS co-located with the component. Chosen over Tailwind /
 * styled-components so the single-component deliverable stays dependency-light
 * and the theme tokens (CSS variables from theme.css) remain the source of look.
 */

const SORT_OPTIONS = [
  { value: "name", label: "Name (A–Z)" },
  { value: "-name", label: "Name (Z–A)" },
  { value: "-average_rating", label: "Highest rated" },
  { value: "average_rating", label: "Lowest rated" },
  { value: "-review_count", label: "Most reviews" },
  { value: "review_count", label: "Fewest reviews" },
];

function readParams() {
  const params = new URLSearchParams(window.location.search);
  return {
    industries: params.getAll("industry"),
    ordering: params.get("ordering") || "-average_rating",
    page: Math.max(1, parseInt(params.get("page") || "1", 10) || 1),
  };
}

function writeParams({ industries, ordering, page }) {
  const params = new URLSearchParams();
  industries.forEach((slug) => params.append("industry", slug));
  if (ordering) params.set("ordering", ordering);
  if (page > 1) params.set("page", String(page));
  const qs = params.toString();
  const next = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
  window.history.replaceState(null, "", next);
}

function Stars({ rating, showValue = true }) {
  const value = Math.max(0, Math.min(5, Number(rating) || 0));
  const full = Math.floor(value);
  const empty = 5 - full;
  return (
    <span className="stars" aria-label={`Rating: ${value.toFixed(1)} out of 5`}>
      {Array.from({ length: full }, (_, i) => (
        <span key={`f${i}`} className="star-full" aria-hidden="true">
          ★
        </span>
      ))}
      {Array.from({ length: empty }, (_, i) => (
        <span key={`e${i}`} className="star-empty" aria-hidden="true">
          ☆
        </span>
      ))}
      {showValue ? <span className="rating-value">{value.toFixed(1)}</span> : null}
    </span>
  );
}

function BrandCard({ brand }) {
  const top = brand.top_review;
  return (
    <article className="card brand-list__card">
      {brand.industry ? (
        <div>
          <span className="badge">{brand.industry.name}</span>
        </div>
      ) : null}
      <h3>
        <a href={`/brand/${brand.slug}/`}>{brand.name}</a>
      </h3>
      <div>
        <Stars rating={brand.average_rating} />
        <span className="meta brand-list__count">
          {" "}
          · {brand.review_count} review{brand.review_count === 1 ? "" : "s"}
        </span>
      </div>
      <p className="excerpt">{brand.short_description}</p>
      {top ? (
        <blockquote className="brand-list__snippet">
          <p>“{top.excerpt}”</p>
          <footer>
            <cite>
              <a href={`/review/${top.slug}/`}>{top.title}</a>
            </cite>
            {top.reviewer_name ? ` — ${top.reviewer_name}` : null}
          </footer>
        </blockquote>
      ) : null}
    </article>
  );
}

export function BrandList({ apiBase = "/api" }) {
  const initial = useMemo(() => readParams(), []);
  const [industries, setIndustries] = useState(initial.industries);
  const [ordering, setOrdering] = useState(initial.ordering);
  const [page, setPage] = useState(initial.page);

  const [options, setOptions] = useState([]);
  const [results, setResults] = useState([]);
  const [count, setCount] = useState(0);
  const [status, setStatus] = useState("loading"); // loading | ready | empty | error
  const [error, setError] = useState(null);

  useEffect(() => {
    writeParams({ industries, ordering, page });
  }, [industries, ordering, page]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(`${apiBase}/industries/`);
        if (!res.ok) throw new Error(`Industries failed (${res.status})`);
        const data = await res.json();
        if (!cancelled) setOptions(data);
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Could not load industries");
          setStatus("error");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiBase]);

  const loadBrands = useCallback(async () => {
    setStatus("loading");
    setError(null);
    const params = new URLSearchParams();
    industries.forEach((slug) => params.append("industry", slug));
    params.set("ordering", ordering);
    params.set("page", String(page));
    params.set("page_size", "10");

    try {
      const res = await fetch(`${apiBase}/brands/?${params.toString()}`);
      if (!res.ok) throw new Error(`Brands failed (${res.status})`);
      const data = await res.json();
      setResults(data.results || []);
      setCount(data.count || 0);
      setStatus((data.results || []).length ? "ready" : "empty");
    } catch (err) {
      setResults([]);
      setCount(0);
      setError(err.message || "Could not load brands");
      setStatus("error");
    }
  }, [apiBase, industries, ordering, page]);

  useEffect(() => {
    loadBrands();
  }, [loadBrands]);

  function toggleIndustry(slug) {
    setPage(1);
    setIndustries((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  }

  function onSortChange(event) {
    setPage(1);
    setOrdering(event.target.value);
  }

  const totalPages = Math.max(1, Math.ceil(count / 10));

  return (
    <div className="brand-list">
      <form
        className="brand-list__controls"
        onSubmit={(e) => e.preventDefault()}
        aria-label="Filter and sort brands"
      >
        <fieldset className="brand-list__filters">
          <legend>Industry</legend>
          <div className="brand-list__filter-options" role="group">
            {options.map((industry) => {
              const checked = industries.includes(industry.slug);
              const id = `industry-${industry.slug}`;
              return (
                <label key={industry.slug} htmlFor={id} className="brand-list__chip">
                  <input
                    id={id}
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleIndustry(industry.slug)}
                  />
                  <span>{industry.name}</span>
                </label>
              );
            })}
            {!options.length && status !== "error" ? (
              <span className="meta">Loading industries…</span>
            ) : null}
          </div>
        </fieldset>

        <div className="brand-list__sort">
          <label htmlFor="brand-sort">Sort by</label>
          <select id="brand-sort" value={ordering} onChange={onSortChange}>
            {SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </form>

      {status === "loading" ? (
        <p className="brand-list__status" role="status">
          Loading brands…
        </p>
      ) : null}

      {status === "error" ? (
        <div className="brand-list__status brand-list__status--error" role="alert">
          <p>Something went wrong: {error}</p>
          <button type="button" onClick={loadBrands}>
            Try again
          </button>
        </div>
      ) : null}

      {status === "empty" ? (
        <p className="brand-list__status" role="status">
          No brands match these filters.
        </p>
      ) : null}

      {status === "ready" ? (
        <>
          <p className="brand-list__summary meta" aria-live="polite">
            Showing {results.length} of {count} brand{count === 1 ? "" : "s"}
          </p>
          <div className="grid">
            {results.map((brand) => (
              <BrandCard key={brand.slug} brand={brand} />
            ))}
          </div>
          {totalPages > 1 ? (
            <nav className="pagination" aria-label="Brand list pages">
              <button
                type="button"
                className="page-numbers"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </button>
              <span className="page-numbers current" aria-current="page">
                {page} / {totalPages}
              </span>
              <button
                type="button"
                className="page-numbers"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              >
                Next
              </button>
            </nav>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
