/* Atlas : planètes procédurales en relief, cohérentes avec leurs dioramas. Aucun asset réseau. */
(() => {
  'use strict';

  const PALETTES = {
    '01_COOKING_RECIPES': [0x102e39, 0x285f68, 0x77a5a0, 0x446a54, 0x8d9764, 0x9c7257, 0xc7be9b, 0x87bcc2, 0xffce79],
    '02_CAMPING_OUTDOORS': [0x112c42, 0x327369, 0x77a99b, 0x315a50, 0x6f8360, 0x817f78, 0xd4dfda, 0xa8d4d0, 0xe0a35f],
    '03_CYBERSECURITY': [0x161b37, 0x364364, 0x637f9b, 0x39485c, 0x738598, 0x796882, 0xb6b9d6, 0x8fa6ef, 0x8ff4dd],
    '04_AI_TECHNOLOGY': [0x221c3d, 0x524467, 0x8c84aa, 0x554467, 0x8d749d, 0x986f94, 0xd4b5d4, 0xb5a2ed, 0xf4c4ff],
    '05_DIY_HOME': [0x26334b, 0x596779, 0xa49484, 0x745753, 0xae855f, 0x968179, 0xd3c5a8, 0xe1ad92, 0xffc68b],
  };
  const NEUTRE = [0x143449, 0x38677e, 0x859fad, 0x476671, 0x839895, 0x827783, 0xd0d6cb, 0xabd5e1, 0xffce79];

  function graine(cle) {
    let h = 2166136261;
    for (const c of String(cle)) h = Math.imul(h ^ c.codePointAt(0), 16777619);
    return h >>> 0;
  }
  const lisser = (t) => t * t * (3 - 2 * t);
  const lier = (a, b, t) => a + (b - a) * t;
  const rampe = (a, b, v) => lisser(Math.max(0, Math.min(1, (v - a) / (b - a))));
  function hasard(x, y, z, seed) {
    let h = seed ^ Math.imul(x, 0x9e3779b1) ^ Math.imul(y, 0x85ebca6b) ^ Math.imul(z, 0xc2b2ae35);
    h = Math.imul(h ^ (h >>> 16), 0x7feb352d);
    h = Math.imul(h ^ (h >>> 15), 0x846ca68b);
    return ((h ^ (h >>> 16)) >>> 0) / 2147483648 - 1;
  }
  function bruit(x, y, z, seed) {
    const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z);
    const dx = lisser(x - ix), dy = lisser(y - iy), dz = lisser(z - iz);
    const a = lier(hasard(ix, iy, iz, seed), hasard(ix + 1, iy, iz, seed), dx);
    const b = lier(hasard(ix, iy + 1, iz, seed), hasard(ix + 1, iy + 1, iz, seed), dx);
    const c = lier(hasard(ix, iy, iz + 1, seed), hasard(ix + 1, iy, iz + 1, seed), dx);
    const d = lier(hasard(ix, iy + 1, iz + 1, seed), hasard(ix + 1, iy + 1, iz + 1, seed), dx);
    return lier(lier(a, b, dy), lier(c, d, dy), dz);
  }
  function relief(x, y, z, seed) {
    const deforme = bruit(x * 2.8 + 4.1, y * 2.8 + 3.7, z * 2.8 - 2.2, seed + 11) * 0.31;
    const X = x + deforme * 0.93, Y = y - deforme * 0.58, Z = z + deforme * 0.69;
    const continent = bruit(X * 2.05 + 1.7, Y * 2.05 - 3.3, Z * 2.05 + 2.9, seed);
    const plateaux = bruit(X * 5.6 - 1.4, Y * 5.6, Z * 5.6 + 1.2, seed + 5);
    const accidents = bruit(X * 15.7, Y * 15.7, Z * 15.7, seed + 17);
    const detail = bruit(x * 43, y * 43, z * 43, seed + 29);
    return 0.075 + 0.62 * continent + 0.27 * plateaux + 0.082 * accidents + 0.028 * detail;
  }
  function rayon(R, h) {
    // L'eau garde un horizon lisse; les continents ont des vallées et chaînes crédibles, pas des pointes régulières.
    return R * (1 + 0.035 * Math.max(0, h) + 0.085 * Math.max(0, h - 0.19) ** 1.40);
  }

  function souderNormales(geo, cols, rows) {
    // BufferGeometry sépare le méridien UV et duplique les pôles. Sans cette soudure l'éclairage y laisse une couture.
    const ns = geo.attributes.normal;
    for (let y = 1; y < rows; y++) {
      const i = y * (cols + 1), j = i + cols;
      const x = ns.getX(i) + ns.getX(j), yy = ns.getY(i) + ns.getY(j), z = ns.getZ(i) + ns.getZ(j);
      const n = Math.hypot(x, yy, z) || 1;
      ns.setXYZ(i, x / n, yy / n, z / n);
      ns.setXYZ(j, x / n, yy / n, z / n);
    }
    for (let x = 0; x <= cols; x++) {
      ns.setXYZ(x, 0, 1, 0);
      ns.setXYZ(rows * (cols + 1) + x, 0, -1, 0);
    }
    ns.needsUpdate = true;
  }

  function modele(T, teinte, R, nom, { categorie, plan } = {}) {
    const cle = typeof categorie === 'string' ? categorie : categorie?.nom;
    const palette = (PALETTES[cle] || NEUTRE).map((hex) => new T.Color(hex));
    const [profond, lagon, ecume, foret, prairie, roche, crete, air, lumieres] = palette;
    if (teinte != null) {
      const t = new T.Color(teinte);
      foret.lerp(t, PALETTES[cle] ? 0.12 : 0.34);
      prairie.lerp(t, PALETTES[cle] ? 0.07 : 0.22);
    }
    if (plan) {
      foret.lerp(new T.Color(plan.sol), .36); prairie.lerp(new T.Color(plan.accent), .23);
      profond.lerp(new T.Color(plan.murs), .31); air.lerp(new T.Color(plan.horizon), .29);
    }
    const techno = plan?.type === 'laboratoire' || cle === '03_CYBERSECURITY' || cle === '04_AI_TECHNOLOGY';
    const nourrit = plan?.type === 'cuisine' || cle === '01_COOKING_RECIPES';
    const montagne = plan?.type === 'refuge' || cle === '02_CAMPING_OUTDOORS';
    const seed = plan?.seed ?? graine(cle + '|' + nom);
    const cols = 176, rows = 96, g = new T.SphereGeometry(R, cols, rows);
    const p = g.attributes.position;
    const colors = new Float32Array(p.count * 3);
    const couleur = new T.Color();
    for (let i = 0; i < p.count; i++) {
      const px = p.getX(i), py = p.getY(i), pz = p.getZ(i), inv = 1 / Math.hypot(px, py, pz);
      const x = px * inv, y = py * inv, z = pz * inv;
      const h = relief(x, y, z, seed);
      const r = rayon(R, h);
      p.setXYZ(i, x * r, y * r, z * r);
      const temperature = 1 - Math.abs(y);
      const humidite = bruit(x * 9 + 0.6, y * 9 - 1.9, z * 9, seed + 71) * 0.54 + 0.48;
      const stries = bruit(x * 35, y * 35, z * 35, seed + 29);
      if (h < 0) {
        couleur.copy(profond).lerp(lagon, rampe(-0.32, -0.014, h));
        couleur.lerp(ecume, 0.52 * rampe(-0.058, 0.0, h)).multiplyScalar(0.98 + stries * 0.045);
      } else {
        couleur.copy(foret).lerp(prairie, rampe(0.13, 0.76, humidite + temperature * 0.13));
        const cote = 1 - rampe(0, 0.043, h);
        couleur.lerp(ecume, cote * 0.57);
        const crag = rampe(0.17, 0.62, h) + Math.max(0, -stries) * 0.17;
        couleur.lerp(roche, Math.min(0.94, crag));
        const neige = rampe(montagne ? 0.24 : 0.35, montagne ? 0.43 : 0.58, h + (1 - temperature) ** 5 * 0.16 + stries * 0.07);
        couleur.lerp(crete, neige * (techno ? 0.52 : 0.88));
        if (nourrit) {
          const cultures = rampe(0.22, 0.62, humidite + stries * 0.27) * rampe(0.03, 0.12, h) * (1 - rampe(0.20, 0.33, h));
          couleur.lerp(lumieres, cultures * 0.21);
        }
        if (techno) {
          // Traces de préférence dans les vallées près des côtes, comme des implantations, sans grilles globales.
          const noyaux = bruit(x * 31, y * 31, z * 31, seed + 91);
          const traces = rampe(0.27, 0.66, noyaux) * (1 - rampe(0.1, 0.22, h)) * rampe(0.025, 0.08, h);
          couleur.lerp(lumieres, traces * 0.80);
        }
        couleur.multiplyScalar(0.98 + stries * 0.075);
      }
      colors[i * 3] = couleur.r;
      colors[i * 3 + 1] = couleur.g;
      colors[i * 3 + 2] = couleur.b;
    }
    p.needsUpdate = true;
    g.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
    g.computeVertexNormals();
    souderNormales(g, cols, rows);
    g.computeBoundingSphere();
    const mat = new T.MeshStandardMaterial({ vertexColors: true, roughness: techno ? 0.63 : 0.87, metalness: techno ? 0.045 : 0.015 });
    const sol = new T.Mesh(g, mat);
    sol.userData.surface = (dir) => {
      const n = Math.hypot(dir.x, dir.y, dir.z);
      const h = n ? relief(dir.x / n, dir.y / n, dir.z / n, seed) : 0;
      return { terre: h >= 0, r: rayon(R, h) };
    };
    // Une fine couche transparente, en bandes déchirées par les vents, reste distincte de la roche.
    if (typeof document !== 'undefined') {
      const toile=document.createElement('canvas'); toile.width=384; toile.height=192;
      const cv=toile.getContext('2d');
      if (cv) {
        const w=toile.width,h=toile.height,img=cv.createImageData(w,h);
        for (let j=0,k=0;j<h;j++) {
          const theta=(j+.5)/h*Math.PI, y=Math.cos(theta), st=Math.sin(theta);
          for(let i=0;i<w;i++,k+=4) {
            const a=(i+.5)/w*2*Math.PI, x=-Math.cos(a)*st,z=Math.sin(a)*st;
            const nuage=.59*bruit(x*4.1+2.8,y*8.8-1.4,z*4.1,seed+101) + .25*bruit(x*13,y*20,z*13,seed+111)
              + .16*bruit(x*27,y*33,z*27,seed+119);
            img.data[k]=235; img.data[k+1]=241; img.data[k+2]=235;
            img.data[k+3]=Math.round(111*rampe(.19,.58,nuage)*Math.min(1,st*2));
          }
        }
        cv.putImageData(img,0,0);
        const carte=new T.CanvasTexture(toile); carte.colorSpace=T.SRGBColorSpace;
        const voile=new T.Mesh(new T.SphereGeometry(R*1.030,88,48),
          new T.MeshBasicMaterial({map:carte,transparent:true,depthWrite:false,opacity:.72}));
        sol.add(voile);
      }
    }
    sol.userData.teinteAtmosphere = air;
    sol.userData.tonBalise = lumieres;
    return sol;
  }

  function atmosphere(T, R, teinte) {
    // Coque arrière : seule la tranche au-delà du globe est visible; hors de la liste des objets cliquables.
    const geo = new T.SphereGeometry(R * 1.038, 84, 52);
    const mat = new T.ShaderMaterial({
      uniforms: { teinte: { value: new T.Color(teinte || 0xb0d3df) } },
      vertexShader: [
        'varying vec3 nVue;',
        'varying vec3 vVue;',
        'void main() {',
        '  vec4 espace = modelViewMatrix * vec4(position, 1.0);',
        '  nVue = normalize(normalMatrix * normal);',
        '  vVue = -espace.xyz;',
        '  gl_Position = projectionMatrix * espace;',
        '}',
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 teinte;',
        'varying vec3 nVue;',
        'varying vec3 vVue;',
        'void main() {',
        '  vec3 n = normalize(nVue);',
        '  float incidence = abs(dot(n, normalize(vVue)));',
        '  float tranche = smoothstep(0.0, 0.14, incidence) * (1.0 - smoothstep(0.14, 0.45, incidence));',
        '  gl_FragColor = vec4(teinte, tranche * 0.28);',
        '  #include <tonemapping_fragment>',
        '  #include <colorspace_fragment>',
        '}',
      ].join('\n'),
      side: T.BackSide, depthWrite: false, transparent: true, blending: T.AdditiveBlending,
    });
    return new T.Mesh(geo, mat);
  }

  window.S2BAtlasRelief = { modele, atmosphere };
})();
