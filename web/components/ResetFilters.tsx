/** «Скинути фільтри»: a bin icon with the words (or the icon alone where space is short). */
export function ResetFilters({ onClick, label = "Скинути фільтри", iconOnly = false }: { onClick: () => void; label?: string; iconOnly?: boolean }) {
  return (
    <button type="button" className={`btn-reset${iconOnly ? " icon-only" : ""}`} onClick={onClick} aria-label={iconOnly ? label : undefined} title={label}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" /></svg>
      {!iconOnly && <span>{label}</span>}
    </button>
  );
}
