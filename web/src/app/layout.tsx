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
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased selection:bg-slate-900 selection:text-white">
        {children}
      </body>
    </html>
  );
}
