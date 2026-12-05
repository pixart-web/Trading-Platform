import type { Metadata } from "next";
import { ApplicationShell } from "@/components/application-shell";
import "./globals.css";
import "./investment.css";

export const metadata: Metadata = {
  title: "PocketAlpha | Investment Workspace",
  description: "Portfolio management, asset research and institutional disclosures with verifiable evidence.",
  icons: {icon: "/brand/pocketalpha-symbol.svg"},
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><ApplicationShell>{children}</ApplicationShell></body></html>;
}
