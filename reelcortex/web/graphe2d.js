/* Rendu des silhouettes 2D et de la transparence des liens (sans DOM ni état global). */
((root) => {
  'use strict';
  function dessinerForme(ctx, x, y, r, forme) {
    ctx.beginPath();
    if (forme === 'diamant') {
      ctx.moveTo(x, y - r);
      ctx.lineTo(x + r * 0.76, y);
      ctx.lineTo(x, y + r);
      ctx.lineTo(x - r * 0.76, y);
      ctx.closePath();
    } else if (forme === 'cristal') {
      ctx.moveTo(x, y - r);
      ctx.lineTo(x + r * 0.7, y - r * 0.42);
      ctx.lineTo(x + r * 0.7, y + r * 0.42);
      ctx.lineTo(x, y + r);
      ctx.lineTo(x - r * 0.7, y + r * 0.42);
      ctx.lineTo(x - r * 0.7, y - r * 0.42);
      ctx.closePath();
    } else {
      ctx.arc(x, y, r, 0, 2 * Math.PI);
      if (forme === 'anneau') {
        ctx.moveTo(x + r * 0.57, y);
        ctx.arc(x, y, r * 0.57, 0, 2 * Math.PI);
        ctx.fill('evenodd');
        return;
      }
    }
    ctx.fill();
  }
  function couleurLien(couleur, opacite) {
    const alpha = Math.round(Math.max(0, Math.min(1, opacite)) * 255);
    return couleur + alpha.toString(16).padStart(2, '0');
  }
  const api = { dessinerForme, couleurLien };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.S2BGraphe2D = api;
})(globalThis);
