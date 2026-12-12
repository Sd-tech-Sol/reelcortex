/* Navigation à hauteur d’œil du diorama. Axe Z : porte côté positif, fond côté négatif. */
const limite = (x, min, max) => Math.max(min, Math.min(max, x));
const PI2 = 2 * Math.PI;
export const SOL = Object.freeze({ xmin: -1.97, xmax: 1.97, zmin: -2.98, zmax: 1.54, y: 2.03 });
export const entreeVisiteur = () => ({ x: 0, z: 1.48, lacet: 0, site: -.045 });

export function orienter(vue, dlacet, dsite) {
  vue.lacet = ((vue.lacet + dlacet + Math.PI) % PI2 + PI2) % PI2 - Math.PI;
  vue.site = limite(vue.site + dsite, -1.08, .97);
  return vue;
}

export function deplacer(vue, avance, lateral, secondes, sol = SOL) {
  const norme = Math.max(1, Math.hypot(avance, lateral));
  const d = 2.25 * limite(secondes, 0, .05) / norme;
  const s = Math.sin(vue.lacet), c = Math.cos(vue.lacet);
  vue.x = limite(vue.x + (s * avance + c * lateral) * d, sol.xmin, sol.xmax);
  vue.z = limite(vue.z + (-c * avance + s * lateral) * d, sol.zmin, sol.zmax);
  return vue;
}

export function regarder(vue, cible, sol = SOL) {
  const dx = cible[0] - vue.x, dz = cible[2] - vue.z;
  if (Math.hypot(dx, dz) > .02) vue.lacet = Math.atan2(dx, -dz);
  vue.site = limite(Math.atan2(cible[1] - sol.y, Math.max(.03, Math.hypot(dx, dz))), -.60, .50);
  return vue;
}

export function direction(vue) {
  const c = Math.cos(vue.site);
  return [Math.sin(vue.lacet) * c, Math.sin(vue.site), -Math.cos(vue.lacet) * c];
}

export function collerVue(T, vue, f, sol = SOL) {
  const p = new T.Vector3(vue.x, sol.y, vue.z);
  const a = p.clone().add(new T.Vector3(...direction(vue)));
  return { p, a, f };
}
