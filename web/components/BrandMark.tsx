/** A brand's emblem as a large, faint mark behind a tile's or card's text (the light and dark variants follow the theme). */
export function BrandMark({ logo, logoDark }: { logo?: string | null; logoDark?: string | null }) {
  if (!logo) return null;
  return (
    <span className="brand-mark" aria-hidden="true">
      <img className={logoDark ? "art-on-light" : undefined} src={logo} alt="" loading="lazy" />
      {logoDark && <img className="art-on-dark" src={logoDark} alt="" loading="lazy" />}
    </span>
  );
}
