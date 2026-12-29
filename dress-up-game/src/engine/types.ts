/** One transparent PNG, cropped to its content and placed on the shared figure canvas. */
export interface LayerDef {
  src: string
  x: number
  y: number
  w: number
  h: number
  z: number
  /** Layers can be hidden by other layers, e.g. shoes hide the bare feet. */
  tag?: string
  hides?: string[]
}
export type LayerMap = Record<string, LayerDef[]>
