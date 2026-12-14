import { useEffect, useLayoutEffect, useState } from "react";

const storageKey = "devstation.zoom";
function initialZoom() {
  try {
    const value = Number(localStorage.getItem(storageKey));
    if (Number.isInteger(value) && value >= 70 && value <= 200) return value;
  } catch {
    /* Use the session default. */
  }
  return 100;
}

export function useZoom(pt: boolean) {
  const [percent, setPercent] = useState(initialZoom);
  function step(delta: number) {
    setPercent((old) =>
      delta === 0 ? 100 : Math.min(200, Math.max(70, old + delta)),
    );
  }
  useLayoutEffect(() => {
    const core = (
      window as Window & {
        __TAURI__?: {
          core?: { invoke: (cmd: string, args: object) => Promise<unknown> };
        };
      }
    ).__TAURI__?.core;
    let active = true;
    const root = document.documentElement;
    function fallback() {
      if (!active) return;
      root.style.zoom = String(percent / 100);
      root.style.setProperty("--scale", String(percent / 100));
    }
    if (core) {
      core
        .invoke("interface_zoom", { percent })
        .then(() => {
          if (active) {
            root.style.zoom = "";
            root.style.removeProperty("--scale");
          }
        })
        .catch(fallback);
    } else fallback();
    try {
      localStorage.setItem(storageKey, String(percent));
    } catch {
      /* Session only. */
    }
    return () => {
      active = false;
    };
  }, [percent]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (!e.ctrlKey || e.altKey || !["+", "=", "-", "0"].includes(e.key))
        return;
      e.preventDefault();
      step(e.key === "0" ? 0 : e.key === "-" ? -10 : 10);
    }
    function wheel(e: WheelEvent) {
      if (!e.ctrlKey || !e.deltaY || !e.cancelable) return;
      e.preventDefault();
      step(e.deltaY < 0 ? 10 : -10);
    }
    window.addEventListener("keydown", key);
    window.addEventListener("wheel", wheel, { passive: false });
    return () => {
      window.removeEventListener("keydown", key);
      window.removeEventListener("wheel", wheel);
    };
  }, []);
  return (
    <div className="zoom" role="group" aria-label="Zoom">
      <button
        type="button"
        title={pt ? "Diminuir (Ctrl −)" : "Zoom out (Ctrl −)"}
        disabled={percent === 70}
        onClick={() => step(-10)}
      >
        −
      </button>
      <button
        type="button"
        title={pt ? "Restaurar zoom (Ctrl 0)" : "Reset zoom (Ctrl 0)"}
        onClick={() => step(0)}
      >
        {percent}%
      </button>
      <button
        type="button"
        title={pt ? "Ampliar (Ctrl +)" : "Zoom in (Ctrl +)"}
        disabled={percent === 200}
        onClick={() => step(10)}
      >
        +
      </button>
    </div>
  );
}
