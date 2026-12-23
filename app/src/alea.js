// Tirages reproductibles : la même graine donne la même suite sur tous les appareils. Sert au
// décor (nuages) et au duel, où les deux téléphones doivent tirer les mêmes canards.

/** Générateur mulberry32 : renvoie une fonction qui donne des nombres dans [0, 1[. */
export function hasardDe(graine) {
  let a = graine >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
