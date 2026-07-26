<script setup lang="ts">
import { computed } from 'vue';
import OmrSheet from './OmrSheet.vue';
import { medicalAdmission2024 } from '../presets/medicalAdmission2024';
import type { OmrSheetConfig } from '../types';

const props = withDefaults(
  defineProps<{
    /** Barcode value shown in the SET CODE strip. */
    setCode?: string;
    /** URL / payload encoded into the QR code. */
    qrData?: string;
    /** Optional override for the title year suffix. */
    year?: string;
    /** Any deep override of the base preset (e.g. change columns, colors). */
    overrides?: Partial<OmrSheetConfig>;
  }>(),
  {
    setCode: '1020324',
    qrData: 'https://exam.example.com',
    year: '2024-25',
  },
);

const config = computed<OmrSheetConfig>(() => {
  const base = structuredClone(medicalAdmission2024);
  base.title!.text = `Medical Admission Question Paper ${props.year}`;
  base.barcodes[0].value = props.setCode;
  base.qrs[0].value = props.qrData;
  return { ...base, ...(props.overrides ?? {}) };
});
</script>

<template>
  <OmrSheet :config="config" />
</template>

<script lang="ts">
export default { name: 'OmrSheetMedical' };
</script>
