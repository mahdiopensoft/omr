import { ref, watchEffect, type Ref, unref } from 'vue';
import QRCode from 'qrcode';

interface Opts {
  value: Ref<string> | string;
  ecc?: 'L' | 'M' | 'Q' | 'H';
  color?: string;
  background?: string;
  margin?: number; // in QR modules
}

/**
 * Returns a Ref<string> of an inline SVG (no width/height attributes) rendering
 * the QR code. Consumer places it inside its own SVG at desired mm size.
 */
export function useQrSvg(opts: Opts) {
  const svg = ref('');
  watchEffect(async () => {
    try {
      const str = await QRCode.toString(unref(opts.value) || ' ', {
        type: 'svg',
        errorCorrectionLevel: opts.ecc ?? 'M',
        color: {
          dark: opts.color ?? '#000',
          light: opts.background ?? '#0000',
        },
        margin: opts.margin ?? 0,
      });
      // Strip the outer <?xml ...?> and root width/height so we can embed:
      svg.value = str
        .replace(/<\?xml.*?\?>/, '')
        .replace(/ (width|height)="[^"]*"/g, '');
    } catch (_) {
      svg.value = '';
    }
  });
  return svg;
}
