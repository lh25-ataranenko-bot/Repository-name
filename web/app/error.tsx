"use client";

import Link from "next/link";

/** Shown inside the normal layout when a page fails to render (the API busy or unreachable, a rate limit). */
export default function Error({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="empty" role="alert">
      <b>Не вдалося завантажити сторінку</b>
      <span>Сервер зараз зайнятий або недоступний. Спробуйте ще раз за хвилину.</span>
      <div className="row" style={{ justifyContent: "center" }}>
        <button className="btn-primary" onClick={reset}>Спробувати ще раз</button>
        <Link className="btn" href="/">На головну</Link>
      </div>
    </div>
  );
}
