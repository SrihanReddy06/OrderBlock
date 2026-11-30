import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'OrderFlow | Institutional OrderBlock Trading Terminal & Intraday Advisor',
  description:
    'Professional quantitative trading terminal reproducing OrderBlock mechanics and capital-aware intraday trading advisor for Indian equities.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0B0E14] text-[#E2E8F0] antialiased">
        {children}
      </body>
    </html>
  );
}
