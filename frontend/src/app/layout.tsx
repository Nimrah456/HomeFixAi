import type { Metadata } from "next";
import "./globals.css";
import AppShell from "@/components/AppShell";

export const metadata: Metadata = {
  title: "FieldPulse AI — Field-Service Triage & Causal Dispatch Intelligence",
  description:
    "Autonomous field-service triage, causal component-failure knowledge graph, 3-way hybrid RAG, and dispatch decision engine.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
