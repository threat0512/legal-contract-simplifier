import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import "./promptlab/promptlab.css";
import { UploadProvider } from "./contexts/UploadContext";
import { PromptLabProvider } from "./contexts/PromptLabContext";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-plus-jakarta",
});

export const metadata: Metadata = {
  title: "Contract Ambiguity Identifier",
  description:
    "Upload your contract and let our tool do the work. We automatically highlight ambiguous clauses, explain why they're unclear in plain English, and help you assess their quality. It's designed for everyone—from developers to business owners—who needs to understand legal documents without a law degree.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={plusJakarta.variable}>
      <body className="font-sans antialised">
        <UploadProvider>
          <PromptLabProvider>{children}</PromptLabProvider>
        </UploadProvider>
      </body>
    </html>
  );
}
