import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Перевірка VIN",
  description: "Що можна дізнатися з VIN: виробник, модель, рік, двигун, комплектація й системи безпеки, відкличні кампанії, скарги власників і краш-тести NHTSA.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
