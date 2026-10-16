import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "LexGraph–PK · Constitution, in context",
  description: "Dated constitutional research with inspectable evidence.",
};
export default function Layout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
