# Renderable code fences

A "renderable" fence is a fenced code block whose *content* is rendered into something
richer than syntax-highlighted text — a mermaid diagram, a graphviz `dot` graph, a
matplotlib/python figure. The whole mechanism is one dispatch point plus one
async-render component per renderer.

## The dispatcher

Register a single component for `code` nodes. Extract the language from the
`language-<lang>` class the parser emits, then branch:

```tsx
import type { Components } from 'react-markdown'

export const CodeBlock: Components['code'] = function CodeBlock({ className, children, ...props }) {
  const lang = /language-(\w+)/.exec(className || '')?.[1]

  if (lang === 'mermaid') return <MermaidBlock  code={text(children)} />
  if (lang === 'dot')     return <GraphvizBlock code={text(children)} />
  if (lang === 'matplotlib' || lang === 'python') {
    // Only render as a figure when the author opted in via a fence attribute
    // (see remark-plugin-patterns.md pattern C); otherwise fall through to highlight.
    if ((props as any)['data-figure']) return <FigureBlock code={text(children)} />
  }

  // Known language → syntax highlight; else plain <code>.
  const resolved = resolveLang(lang)
  if (resolved) {
    const html = highlight(text(children), resolved)
    return <code className={`hljs language-${resolved}`} dangerouslySetInnerHTML={{ __html: html }} />
  }
  return <code className={className} {...props}>{children}</code>
}

const text = (children: unknown) => String(children).replace(/\n$/, '')
```

Notes:
- Trim the trailing newline (`replace(/\n$/, '')`) — the parser appends one to fenced
  content.
- Branch on `lang` first; the highlight/plain fallthrough handles everything else.
- If you support fence attributes, read them off `props` (`data-*`), which requires the
  `node.meta` → `hProperties` remark plugin (info-strings don't reach the component
  otherwise). See `remark-plugin-patterns.md` pattern C.

## The async-render component template

A renderable component (diagram or figure) shares a recurring shape:

1. **Dynamic import** the heavy renderer once (module-scope singleton + in-flight promise;
   don't cache a *rejected* promise, or one failed chunk fetch poisons the session).
2. **Track theme** via a `MutationObserver` on `document.documentElement`'s `data-theme`
   (plus a `prefers-color-scheme` media query), so a light/dark toggle re-renders.
3. **Render asynchronously** into SVG/markup, guarding against unmount with a `cancelled`
   flag; on error, show the message and fall back to the raw source in a `<pre>`.
4. **Clean up** any orphan DOM the renderer injects on unmount/error.

Sketch for a `GraphvizBlock` (mirrors a mermaid-style component; the renderer here is
`@hpcc-js/wasm` / `viz.js`, but the *shape* is renderer-agnostic):

```tsx
import { useEffect, useState, useRef } from 'react'

let vizLoad: Promise<any> | null = null
function getViz() {
  if (!vizLoad) {
    vizLoad = import('@hpcc-js/wasm/graphviz')
      .then((m) => m.Graphviz.load())
      .catch((e) => { vizLoad = null; throw e })  // don't cache rejection
  }
  return vizLoad
}

function useTheme() {
  const read = () => document.documentElement.getAttribute('data-theme') ?? 'light'
  const [theme, setTheme] = useState(read)
  useEffect(() => {
    const obs = new MutationObserver(() => setTheme(read()))
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
    return () => obs.disconnect()
  }, [])
  return theme
}

export function GraphvizBlock({ code }: { code: string }) {
  const theme = useTheme()
  const [state, setState] = useState<{ status: 'loading' } | { status: 'ok'; svg: string } | { status: 'err'; msg: string }>({ status: 'loading' })

  useEffect(() => {
    let cancelled = false
    setState({ status: 'loading' })
    getViz()
      .then((viz) => { if (!cancelled) setState({ status: 'ok', svg: viz.layout(code, 'svg', 'dot') }) })
      .catch((e) => { if (!cancelled) setState({ status: 'err', msg: String(e) }) })
    return () => { cancelled = true }
  }, [code, theme])  // theme in deps so a toggle re-lays-out with themed colors

  if (state.status === 'loading') return <div className="diagram-loading">Rendering…</div>
  if (state.status === 'err') return <div className="diagram-error"><div>{state.msg}</div><pre>{code}</pre></div>
  // Safe: SVG generated locally from author's own source.
  return <div className="diagram" dangerouslySetInnerHTML={{ __html: state.svg }} />
}
```

A matplotlib/python `FigureBlock` follows the same skeleton, differing only in the
renderer (e.g. a Pyodide worker or a build-time image), and often gates on a fence
attribute (`{figure}` / `{render}`) so ordinary python fences stay syntax-highlighted.

## Security

These components inject renderer-produced SVG via `dangerouslySetInnerHTML`. That is only
acceptable because the SVG is generated locally from the *author's own* fence content
(and, for mermaid, with `securityLevel: 'strict'`). Never inject markup derived from
untrusted input this way.
