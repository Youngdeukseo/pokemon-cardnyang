import recoveryCatalog from './bundleRecoveryCatalog.json' with { type: 'json' };

// Official catalog records missing from an older published price snapshot.
// Prefer collected records when they become available.
const recoveredS2 = [
  { number: 'S2-093', name: '가라르광산', card_type: '스타디움', artist: '5ban Graphics' },
  { number: 'S2-094', name: '스피드 번개 에너지', card_type: '특수 에너지', artist: '' },
].map(card => ({
  ...card,
  card_id: `S2:${card.number}`,
  series_code: 'S2',
  series_name: '반역크래시',
  rarity: 'U',
  cardnyang_price: null,
  sold_out: null,
  image_url: `images/S2_${card.number}.webp`,
}));

const pinned = new Map(recoveredS2.map(card => [card.card_id, card]));

function archivedCard(id) {
  const match = /^([^:]+):(.+)-(\d+)$/.exec(id);
  if (!match || match[1].toUpperCase() !== match[2].toUpperCase()) return null;
  const [, seriesCode, , number] = match;
  const series = Object.hasOwn(recoveryCatalog, seriesCode.toUpperCase())
    ? recoveryCatalog[seriesCode.toUpperCase()] : null;
  const entry = series?.[1][number.padStart(3, '0')];
  if (!entry) return null;
  const [name, artist, printed_total, image] = entry;
  return {
    card_id: id, number: `${seriesCode}-${number}`, series_code: seriesCode,
    series_name: series[0], name, artist, printed_total,
    image_url: image ? `images/${image}` : '',
    cardnyang_price: null, sold_out: null, quantity: {},
  };
}

export function withRecoveredCards(cards, previous = [], bundles = []) {
  const attachLocalImage = card => {
    if (card.image_url) return card;
    const image = archivedCard(card.card_id)?.image_url;
    return image ? { ...card, image_url: image } : card;
  };
  const linked = cards.map(attachLocalImage);
  const active = new Map(linked.map(card => [card.card_id, card]));
  const remembered = new Map(previous.map(card => [card.card_id, card]));
  const recovered = [];
  const append = (id, snapshot) => {
    if (active.has(id)) return;
    const card = remembered.get(id) || (snapshot?.card_id === id ? snapshot : null)
      || pinned.get(id) || archivedCard(id);
    if (card?.name) {
      const row = attachLocalImage({ ...card, quantity: card.quantity || {} });
      active.set(id, row);
      recovered.push(row);
    }
  };
  if (cards.some(card => card.series_code?.toUpperCase() === 'S2')) {
    for (const id of pinned.keys()) append(id);
  }
  for (const bundle of bundles) {
    for (const item of bundle.items) append(item.card_id, item.card_snapshot);
  }
  if (recovered.length) return [...linked, ...recovered];
  return linked.some((card, i) => card !== cards[i]) ? linked : cards;
}

export function rememberBundleCards(items, cards) {
  return items.map(item => {
    if (item.card_snapshot) return item;
    const card = cards.find(row => row.card_id === item.card_id);
    if (!card?.name) return item;
    const { card_id, number, series_code, series_name, name, artist,
      rarity, image_url, printed_total } = card;
    return { ...item, card_snapshot: {
      card_id, number, series_code, series_name, name, artist, rarity, image_url,
      printed_total, cardnyang_price: null, sold_out: null,
    } };
  });
}
