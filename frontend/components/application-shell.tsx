"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { LiveModeIndicator } from "./live-mode-indicator";
import { PocketAlphaLogo } from "./pocketalpha-logo";

const groups = [
  { title: "INVESTMENT WORKSPACE", items: [["Market Intelligence", "/overview", "01"], ["Markets & analysis", "/", "02"], ["Portfolio", "/#portfolio", "03"], ["Institutional investors", "/institutions", "04"]] },
  { title: "RESEARCH", items: [["Watchlists", "/#watchlists", "05"], ["Scanner", "/#scanner", "06"], ["Strategies", "/capabilities/strategies", "07"], ["Backtesting", "/capabilities/backtesting", "08"], ["Research Factory", "/capabilities/research", "09"]] },
  { title: "TRADING & CONTROL", items: [["Paper Trading", "/paper", "10"], ["Risk", "/capabilities/risk", "11"], ["Live Trading", "/live-trading", "12"], ["System Health", "/system", "13"]] },
];

export function ApplicationShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return <div className="terminal-shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="primary-sidebar" aria-label="Main navigation">
      <Link className="terminal-brand" href="/overview" aria-label="PocketAlpha — home"><PocketAlphaLogo/><span><strong>PocketAlpha</strong><small>INVESTMENT TERMINAL</small></span></Link>
      <nav className="primary-nav" aria-label="Main navigation">{groups.map(group => <div className="nav-group" key={group.title}><small>{group.title}</small>{group.items.map(([label, href, icon]) => <Link key={label} href={href} aria-current={pathname === href ? "page" : undefined}><span className="nav-index" aria-hidden="true">{icon}</span>{label}</Link>)}</div>)}</nav>
      <div className="system-rail"><small>WORKSPACE</small><span>Research with provenance</span><span>Real execution remains gated</span><b>Market Intelligence · 0.4</b></div>
    </aside>
    <div className="terminal-stage">
      <header className="terminal-topbar">
        <div className="workspace-breadcrumb">Workspace <span>/</span> <strong>{pathname === "/institutions" ? "Institutional investors" : pathname === "/overview" ? "Market Intelligence" : "Investment research"}</strong></div>
        <Link className="global-search" href="/#search">Search assets, markets and securities <kbd>/</kbd></Link>
        <LiveModeIndicator />
        <div className="operator-avatar" aria-label="Private operator workspace">PA</div>
      </header>
      <main id="main-content" className="terminal-content">{children}</main>
      <footer className="app-statusbar"><span>PocketAlpha · private investment workspace</span><span>Source timestamps in UTC · scores are not probabilities</span></footer>
    </div>
  </div>;
}
