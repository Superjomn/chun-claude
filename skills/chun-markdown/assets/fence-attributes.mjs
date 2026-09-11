// Copy into the host Markdown pipeline; no runtime dependencies.
export function parseFenceAttributes(meta) {
  if (typeof meta !== 'string' || !/^\s*\{[\s\S]*\}\s*$/.test(meta)) return {};
  const body = meta.trim().slice(1, -1);
  const token = /([a-z][\w-]*)(?:\s*=\s*("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,="']+))?/gy;
  const values = {};
  let pos = 0;
  while (pos < body.length) {
    const separator = /^[\s,]+/.exec(body.slice(pos));
    if (separator) pos += separator[0].length;
    if (pos === body.length) break;
    token.lastIndex = pos;
    const match = token.exec(body);
    if (!match) return {}; // malformed metadata never partially enables rendering
    pos = token.lastIndex;
    if (pos < body.length && !/[\s,]/.test(body[pos])) return {};
    const [, key, raw] = match;
    if (['render', 'figure', 'hide'].includes(key)) {
      if (raw !== undefined && raw !== 'true' && raw !== 'false') return {};
      values[`data-${key}`] = raw === 'false' ? 'false' : 'true';
    } else if (key === 'caption' && raw !== undefined) {
      values['data-caption'] = /^["']/.test(raw)
        ? raw.slice(1, -1).replace(/\\([\\"'])/g, '$1') : raw;
    }
  }
  return values;
}

export function shouldRenderFence(language, properties = {}) {
  const enabled = key => properties[key] === true || properties[key] === 'true';
  return language === 'mermaid' ||
    (['dot', 'python', 'matplotlib'].includes(language) &&
      (enabled('data-render') || enabled('data-figure')));
}
