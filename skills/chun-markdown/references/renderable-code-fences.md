# Renderable code fences

Use the host's block-level rendering hook. A React Markdown `code` renderer sits inside a
`pre`; returning a figure there creates invalid nesting. This sketch dispatches from `pre`
and leaves the ordinary code/highlighting path intact. Copy the
[fence helpers](../assets/fence-attributes.mjs) into the host project first.

```tsx
import { Children, isValidElement } from 'react'
import type { ReactElement } from 'react'
import { shouldRenderFence } from './fence-attributes.mjs'

type CodeProps = { className?: string; children?: unknown } & Record<string, unknown>

export function FenceBlock({ children }: { children?: React.ReactNode }) {
  const child = Children.toArray(children)[0]
  if (!isValidElement(child)) return <pre>{children}</pre>
  const props = (child as ReactElement<CodeProps>).props
  const lang = /language-([\w-]+)/.exec(props.className || '')?.[1]
  if (!shouldRenderFence(lang, props)) return <pre>{children}</pre>
  const code = String(props.children ?? '').replace(/\n$/, '')
  const caption = typeof props['data-caption'] === 'string' ? props['data-caption'] : undefined
  if (lang === 'dot') return <figure><GraphvizBlock code={code} />{caption && <figcaption>{caption}</figcaption>}</figure>
  if (lang === 'mermaid') return <MermaidBlock code={code} />
  // Python/matplotlib: resolve a prebuilt figure using the host's artifact mapping.
  // Until an artifact exists, keep the source visible. Do not execute it during rendering.
  return <pre>{children}</pre>
}
```

Register `FenceBlock` as the host's `pre` component and preserve its existing props/classes
when adapting this sketch. `MermaidBlock` is a host-supplied renderer with strict security
and error fallback. The metadata parser from [remark patterns](remark-plugin-patterns.md)
must run first. Inline code never enters this block dispatcher.

## Graphviz component

This client rendering example is safe to server-render: its first output is a loading state
and all browser work happens in an effect. Install the host-compatible Graphviz and DOMPurify
packages when adding this renderer; this skill does not install them automatically.

```tsx
import { useEffect, useState } from 'react'
import DOMPurify from 'dompurify'

type Viz = { layout: (code: string, format: string, engine: string) => string }
let vizLoad: Promise<Viz> | null = null
function getViz() {
  if (!vizLoad) {
    vizLoad = import('@hpcc-js/wasm/graphviz')
      .then((m) => m.Graphviz.load())
      .catch((e) => { vizLoad = null; throw e })
  }
  return vizLoad
}

export function GraphvizBlock({ code }: { code: string }) {
  const [state, setState] = useState<{ status: 'loading' } | { status: 'ok'; svg: string } | { status: 'err'; msg: string }>({ status: 'loading' })
  useEffect(() => {
    let cancelled = false
    setState({ status: 'loading' })
    getViz()
      .then((viz) => {
        if (cancelled) return
        const svg = DOMPurify.sanitize(viz.layout(code, 'svg', 'dot'), {
          USE_PROFILES: { svg: true, svgFilters: true },
        })
        setState({ status: 'ok', svg })
      })
      .catch((e) => { if (!cancelled) setState({ status: 'err', msg: String(e) }) })
    return () => { cancelled = true }
  }, [code])

  if (state.status === 'loading') return <div role="status">Rendering…</div>
  if (state.status === 'err') return <div><p>{state.msg}</p><pre>{code}</pre></div>
  return <div className="diagram" dangerouslySetInnerHTML={{ __html: state.svg }} />
}
```

Sanitize generated inline SVG even when the DOT was authored locally. Mermaid should also
use strict security and sanitization at the injection boundary. Keep source/error text escaped.
Static image embedding is an alternative to inline SVG. Theme handling belongs to the host:
a light panel works in both themes; a CSS inversion rule requires checking actual colors.
Re-render on theme changes only if the renderer actually uses theme-specific parameters.

Python execution is a separate authoring operation requiring a suitable execution environment
and task authorization. Neither `{figure}` nor `{render}` makes arbitrary source safe to run.
