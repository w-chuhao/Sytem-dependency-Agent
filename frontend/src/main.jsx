import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles/index.css";

// Entry point for the Vite frontend application.
const root = document.getElementById("app");
if (root) {
  createRoot(root).render(<App />);
}
