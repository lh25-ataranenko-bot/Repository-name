import type { Metadata, Viewport } from "next";
import { CompareTray } from "@/components/CompareTray";
import { ToTop } from "@/components/ToTop";
import { Touch } from "@/components/Touch";
import { Header } from "@/components/Header";
import { THEME_BOOT } from "@/lib/theme";
import { StoreProvider } from "@/lib/store";
import "@/lib/forward.server";
// Fonts are served from this site (no request to Google before the page can render); only the needed alphabets download.
import "@fontsource/exo-2/600.css";
import "@fontsource/exo-2/700.css";
import "@fontsource/exo-2/800.css";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "AutoWise", template: "%s · AutoWise" },
  description: "Порівняння конкретних модифікацій автомобілів: витрати, надійність, вартість володіння.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uk" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT }} />
      </head>
      <body>
        <StoreProvider>
          <Header />
          <main className="wrap view-enter">{children}</main>
          <footer className="footer"><div className="wrap">AutoWise · Характеристики з відкритих джерел (виробники, Euro NCAP, NHTSA, Wikidata та ін.); у кожної модифікації вказані джерело, дата оновлення і статус перевірки. Оцінки й розрахунки довідкові — перед купівлею перевіряйте авто наживо. Емблеми марок належать їхнім власникам. Курс валют — НБУ. Ціни на пальне — середні по Україні, джерело: <a href="https://azs24.com.ua/" target="_blank" rel="noopener">АЗС24 (azs24.com.ua)</a>, CC BY 4.0.</div></footer>
          <CompareTray />
          <ToTop />
          <Touch />
        </StoreProvider>
      </body>
    </html>
  );
}
