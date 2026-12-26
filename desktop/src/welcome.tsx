import React from "react";
import mark from "./mark.svg";
import "./welcome.css";

export function Welcome({ lang, stage }: {
  lang: "pt" | "en";
  stage: "sources" | "inventory";
}) {
  const pt = lang === "pt";
  return (
    <section className="dev-welcome" aria-labelledby="welcome-title">
      <div className="welcome-content">
        <div className="welcome-emblem" aria-hidden="true">
          <img src={mark} alt="" />
        </div>
        <h1 id="welcome-title">Devstation</h1>
        <p className="welcome-version">BETA 2.13</p>
        <div className="welcome-reading" role="status" aria-live="polite" aria-busy="true">
          <h2>{pt ? "Verificando seu sistema…" : "Scanning your system…"}</h2>
          <p>{stage === "sources"
            ? pt ? "Consultando as fontes de versões…" : "Checking version sources…"
            : pt ? "Identificando aplicativos e pacotes instalados…" : "Detecting installed applications and packages…"}</p>
          <div className="welcome-progress" role="progressbar" aria-label={pt ? "Leitura em andamento" : "Scan in progress"} />
          <p className="welcome-hint">{pt ? "A visão geral abrirá automaticamente." : "The overview will open automatically."}</p>
        </div>
      </div>
    </section>
  );
}
