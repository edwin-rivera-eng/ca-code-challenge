import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrandList } from "./BrandList.jsx";
import "./brand-list.css";

const rootEl = document.getElementById("brand-list-root");

if (rootEl) {
  const apiBase = rootEl.dataset.apiBase || "/api";
  createRoot(rootEl).render(
    <StrictMode>
      <BrandList apiBase={apiBase} />
    </StrictMode>
  );
}
