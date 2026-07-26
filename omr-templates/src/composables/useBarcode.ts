import { computed, type Ref, unref } from 'vue';
import JsBarcode from 'jsbarcode';

interface Opts {
  value: Ref<string> | string;
  format?: 'CODE128' | 'CODE39' | 'EAN13';
  displayValue?: boolean;
  color?: string;
  background?: string;
  height?: number; // in the internal (arbitrary) unit; we normalise via viewBox
  fontSize?: number;
  margin?: number;
}

/**
 * Returns a Ref<string> of an inline SVG (no width/height attributes) rendering
 * the barcode. The consumer places it inside its own SVG with a viewBox in mm.
 */
export function useBarcodeSvg(opts: Opts) {
  return computed(() => {
    const svgNs = 'http://www.w3.org/2000/svg';
    const svg = typeof document !== 'undefined'
      ? document.createElementNS(svgNs, 'svg')
      : null;
    if (!svg) return '';
    try {
      JsBarcode(svg, unref(opts.value) || ' ', {
        format: opts.format ?? 'CODE128',
        displayValue: opts.displayValue ?? false,
        lineColor: opts.color ?? '#000',
        background: opts.background ?? 'transparent',
        height: opts.height ?? 40,
        fontSize: opts.fontSize ?? 12,
        margin: opts.margin ?? 0,
      });
    } catch (_) {
      return '';
    }
    return svg.outerHTML;
  });
}
