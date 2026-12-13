const plain = (text: string) =>
  text.replace(/đ/g, 'd').replace(/Đ/g, 'D').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

/** Items whose label contains every typed word (accents and case ignored); prefix matches first, the rest in their given order. */
export function commandRank<T extends { label: string }>(items: T[], query: string): T[] {
  const words = plain(query).split(/\s+/).filter(Boolean);
  if (!words.length) return items;
  const scored = items.flatMap((item, index) => {
    const label = plain(item.label);
    if (!words.every((word) => label.includes(word))) return [];
    const labelWords = label.split(/\s+/);
    const score =
      label === words.join(' ')
        ? 0
        : labelWords[0].startsWith(words[0])
          ? 1
          : labelWords.some((w) => w.startsWith(words[0]))
            ? 2
            : 3;
    return [{ item, score, index }];
  });
  return scored.sort((a, b) => a.score - b.score || a.index - b.index).map((entry) => entry.item);
}
