export function parseVariant(name) {
  if (!name || !name.includes('=')) {
    return {};
  }

  return name
    .split(',')
    .map((part) => part.trim())
    .filter(Boolean)
    .reduce((variant, part) => {
      const equalIndex = part.indexOf('=');
      if (equalIndex <= 0) {
        return variant;
      }

      const key = part.slice(0, equalIndex).trim();
      const value = part.slice(equalIndex + 1).trim();
      if (key) {
        variant[key] = value;
      }
      return variant;
    }, {});
}
