import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";

import { Providers } from "@/components/Providers";

import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { template: "%s | EconBrief", default: "EconBrief" },
  description: "From economic data to research insight.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-AU" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      {/* Browser extensions (e.g. Grammarly) add attributes to <body> before React loads.
          This ignores attribute mismatches on <body> only, not in its children. */}
      <body className="min-h-full flex flex-col" suppressHydrationWarning>
        <header className="border-b border-zinc-200 print:hidden dark:border-zinc-800">
          <div className="mx-auto flex w-full max-w-3xl items-center px-6 py-3">
            <Link href="/" className="font-semibold tracking-tight">
              EconBrief
            </Link>
            <nav aria-label="Main" className="ml-auto flex gap-4 text-sm">
              <Link href="/comparisons" className="hover:underline">
                Comparisons
              </Link>
              <Link href="/compare" className="hover:underline">
                Compare
              </Link>
              <Link href="/briefs" className="hover:underline">
                Briefs
              </Link>
            </nav>
          </div>
        </header>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
