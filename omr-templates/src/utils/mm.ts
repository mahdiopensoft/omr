/** Unit conversion helpers. Internal engine always works in mm. */
export const MM_PER_INCH = 25.4;
export const mmToPt = (mm: number) => (mm / MM_PER_INCH) * 72;
export const ptToMm = (pt: number) => (pt / 72) * MM_PER_INCH;
export const mmToPx = (mm: number, dpi = 96) => (mm / MM_PER_INCH) * dpi;
export const pxToMm = (px: number, dpi = 96) => (px / dpi) * MM_PER_INCH;

/** Convert a millimetre font size to an SVG-friendly value.
 * SVG font-size is unit-agnostic inside a viewBox measured in mm,
 * so a font-size of "3" inside a 210x297 viewBox is 3 mm tall. */
export const fontMm = (mm: number) => mm;
