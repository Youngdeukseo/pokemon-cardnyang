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

export function withRecoveredCards(cards, previous = []) {
  if (!cards.some(card => card.series_code?.toUpperCase() === 'S2')) return cards;
  const ids = new Set(cards.map(card => card.card_id));
  const missing = recoveredS2.filter(card => !ids.has(card.card_id));
  return missing.length ? [...cards, ...missing.map(card => ({
    ...card,
    quantity: previous.find(row => row.card_id === card.card_id)?.quantity || {},
  }))] : cards;
}
