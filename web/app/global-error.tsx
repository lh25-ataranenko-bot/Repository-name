"use client";

/** Last resort when the root layout itself fails: a plain page of its own (it replaces the whole document). */
export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="uk">
      <body style={{ fontFamily: "system-ui, sans-serif", padding: "48px 16px", textAlign: "center" }}>
        <h1 style={{ fontSize: 22 }}>Не вдалося завантажити AutoWise</h1>
        <p>Сервер зараз зайнятий або недоступний. Спробуйте ще раз за хвилину.</p>
        <button onClick={reset} style={{ padding: "10px 18px", fontSize: 16 }}>Спробувати ще раз</button>
      </body>
    </html>
  );
}
