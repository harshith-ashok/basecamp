export type FileKind = 'markdown' | 'image' | 'pdf' | 'other'

const IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'bmp'])

export function fileExt(name: string): string {
  const i = name.lastIndexOf('.')
  return i === -1 ? '' : name.slice(i + 1).toLowerCase()
}

export function fileKind(name: string): FileKind {
  const ext = fileExt(name)
  if (ext === 'md') return 'markdown'
  if (IMAGE_EXTS.has(ext)) return 'image'
  if (ext === 'pdf') return 'pdf'
  return 'other'
}

const KIND_GLYPH: Record<FileKind, string> = {
  markdown: '▤',
  image: '🖼',
  pdf: '📑',
  other: '·',
}

export function fileGlyph(name: string): string {
  return KIND_GLYPH[fileKind(name)]
}
