import catalog from './cardRarityCatalog.json' with { type: 'json' };

// Korean official detail pages checked against these exact card numbers.
const verified = {
  'S2-002': 'C', 'S2-004': 'C', 'S2-029': 'C', 'S2-033': 'C',
  'S2-038': 'C', 'S2-048': 'U', 'S2-058': 'C', 'S2-093': 'U', 'S2-094': 'U',
  'S3-054': 'C', 'S3-055': 'C', 'S3-059': 'C', 'S3-060': 'U', 'S3-068': 'C',
};

export function bundleCardRarity(card) {
  const rarity = String(card?.rarity ?? '').trim().toUpperCase();
  const stored = /^(?:[A-Z]+|미러|복각)$/.test(rarity) && !['N', 'NA', 'NONE', 'NULL'].includes(rarity)
    ? rarity : '';
  const id = String(card?.card_id ?? card?.number ?? '').split(':').at(-1).split(' · ')[0].trim().toUpperCase();
  const print = id.match(/^(.+)-(\d+)$/);
  // Variant suffixes are part of the card ID and have their own recorded rarity.
  if (!print || stored === '미러' || stored === '복각') return stored;
  const [, series, number] = print;
  return verified[id] || catalog.sets[series]?.[number.padStart(3, '0')] || stored;
}
