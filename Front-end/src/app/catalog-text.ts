// Some legacy catalog entries contain UTF-8 read as code page 850.
const LEGACY_CATALOG_CHARACTERS = new Map<string, string>([
  ["├Ç", "À"], ["├ü", "Á"], ["├é", "Â"], ["├â", "Ã"],
  ["├ë", "É"], ["├è", "Ê"], ["├ì", "Í"], ["├ô", "Ó"],
  ["├ö", "Ô"], ["├ò", "Õ"], ["├Ü", "Ú"], ["├ç", "Ç"],
  ["├á", "à"], ["├í", "á"], ["├ó", "â"], ["├ú", "ã"],
  ["├®", "é"], ["├¬", "ê"], ["├¡", "í"], ["├│", "ó"],
  ["├┤", "ô"], ["├Á", "õ"], ["├║", "ú"], ["├º", "ç"],
  ["ÔÇö", "—"], ["ÔÇô", "–"], ["ÔÇÖ", "’"],
]);
const LEGACY_CATALOG_SEQUENCE = new RegExp(Array.from(LEGACY_CATALOG_CHARACTERS.keys()).join('|'), 'g');

export function repairCatalogText(text: string): string {
  return text.replace(LEGACY_CATALOG_SEQUENCE, sequence => LEGACY_CATALOG_CHARACTERS.get(sequence) ?? sequence);
}

