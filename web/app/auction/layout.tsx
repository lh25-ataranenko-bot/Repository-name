import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Калькулятор аукціонів США",
  description: "Copart та IAAI: за VIN і даними лоту — очікувана ставка, рекомендована максимальна ставка, доставка, розмитнення і повна вартість авто в Україні.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
