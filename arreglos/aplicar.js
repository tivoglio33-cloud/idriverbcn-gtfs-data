// ------------------------------------------------------------------
// ARREGLOS DE RECORRIDO (22/12/2026)
//
// Sitios, revisados UNO A UNO por Alberto, donde el dibujo de TMB se sale
// de la calzada (corta una rotonda, un ramal...). En cada uno se cambia
// ese trocito por el camino por la calle. Todo lo demás es TMB tal cual.
//
// REGLA DE ORO: manda TMB. Un arreglo solo se pone si el dibujo de TMB en
// ese trozo es IDÉNTICO al que había cuando Alberto lo revisó. Si TMB lo
// cambia (desvío, obras, lo corrige), el arreglo no se pone y sale TMB.
//
// Uso: node arreglos/aplicar.js entrada.json [salida.json]
// Si algo falla, no se toca el archivo.
// ------------------------------------------------------------------
const fs = require('fs'), path = require('path');
const MAX_DIF = 2.5;   // metros: lo que puede diferir TMB para seguir siendo "lo mismo"
const RAD = Math.PI / 180, R = 6371000;
function rel(p, q) { return [(q[1] - p[1]) * RAD * Math.cos(p[0] * RAD) * R, (q[0] - p[0]) * RAD * R]; }
const dist = (p, q) => Math.hypot(...rel(p, q));
function aSegmento(p, a, b) { // distancia y posición (0-1) de p sobre a-b
  const A = rel(p, a), B = rel(p, b), dx = B[0] - A[0], dy = B[1] - A[1], L = dx * dx + dy * dy;
  const t = L ? Math.max(0, Math.min(1, -(A[0] * dx + A[1] * dy) / L)) : 0;
  return { d: Math.hypot(A[0] + t * dx, A[1] + t * dy), t };
}
const aLinea = (p, L) => { let m = Infinity; for (let i = 1; i < L.length; i++) m = Math.min(m, aSegmento(p, L[i - 1], L[i]).d); return m; };
const largo = (L) => { let s = 0; for (let i = 1; i < L.length; i++) s += dist(L[i - 1], L[i]); return s; };
function densa(L, paso) {
  const o = [];
  for (let i = 1; i < L.length; i++) {
    const n = Math.max(1, Math.ceil(dist(L[i - 1], L[i]) / paso));
    for (let k = 0; k < n; k++) o.push([0, 1].map((c) => L[i - 1][c] + (L[i][c] - L[i - 1][c]) * k / n));
  }
  o.push(L[L.length - 1]); return o;
}
// Devuelve el recorrido con el arreglo puesto, o null si no encaja.
function poner(ruta, a) {
  const [ini, fin] = [a.viejo[0], a.viejo[a.viejo.length - 1]], lv = largo(a.viejo);
  const pts = densa(a.viejo, 5);
  for (let i = 1; i < ruta.length; i++) {
    const s = aSegmento(ini, ruta[i - 1], ruta[i]);
    if (s.d > MAX_DIF) continue;
    let acum = -dist(ruta[i - 1], ruta[i]) * s.t;
    for (let j = i; j < ruta.length && acum < lv + 10; j++) {
      const e = aSegmento(fin, ruta[j - 1], ruta[j]), l = dist(ruta[j - 1], ruta[j]);
      if (e.d <= MAX_DIF && Math.abs(acum + l * e.t - lv) < 6) {
        const trozo = [ini, ...ruta.slice(i, j), fin];
        if (pts.every((p) => aLinea(p, trozo) <= MAX_DIF) && densa(trozo, 5).every((p) => aLinea(p, a.viejo) <= MAX_DIF)) {
          const r = [...ruta.slice(0, i), ...a.nuevo, ...ruta.slice(j)];
          return r.filter((p, k) => !k || dist(p, r[k - 1]) > 0.3);
        }
      }
      acum += l;
    }
  }
  return null;
}
function aplicar(D, arreglos) {
  const cuenta = { puestos: 0, no: [] };
  for (const a of arreglos) {
    let n = 0;
    for (const v of (D[a.linea] || {}).variantes || []) {
      if (!Array.isArray(v[a.sentido]) || v[a.sentido].length < 2) continue;
      const r = poner(v[a.sentido], a);
      if (r) { v[a.sentido] = r; n++; }
    }
    if (n) cuenta.puestos++; else cuenta.no.push(a.num + ' (' + a.linea + ' ' + a.sentido + ')');
  }
  return cuenta;
}
module.exports = { aplicar };
if (require.main === module) {
  const [ent, sal] = [process.argv[2], process.argv[3] || process.argv[2]];
  const D = JSON.parse(fs.readFileSync(ent, 'utf8'));
  const arreglos = JSON.parse(fs.readFileSync(path.join(__dirname, 'arreglos.json'), 'utf8'));
  const c = aplicar(D, arreglos);
  fs.writeFileSync(sal, JSON.stringify(D));
  console.log('Arreglos de recorrido: ' + c.puestos + ' de ' + arreglos.length + ' puestos.');
  if (c.no.length) console.log('Sin poner porque TMB ha cambiado ese trozo o hoy no hay esa línea (sale TMB): ' + c.no.join(', '));
}
