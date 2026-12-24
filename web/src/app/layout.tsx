import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GetHired — Real-Time Jobs, Internships & Walk-In Drives",
  description:
    "Near-real-time job, internship, and walk-in drive aggregator tailored for MCA final-year students in India.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased selection:bg-emerald-500/30 selection:text-emerald-200">
        {children}
      </body>
    </html>
  );
}
