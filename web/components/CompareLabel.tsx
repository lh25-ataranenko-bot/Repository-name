/** The label of the "add to comparison" button: «+ Порівняти», or a check in a circle with «Додано» / «У порівнянні». */
export function CompareLabel({ on, short = false }: { on: boolean; short?: boolean }) {
  if (!on) return <>+ Порівняти</>;
  return (
    <span className="cmp-on">
      <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9" /><path d="M5.8 10.4l2.8 2.8 5.6-6" /></svg>
      {short ? "Додано" : "У порівнянні"}
    </span>
  );
}
