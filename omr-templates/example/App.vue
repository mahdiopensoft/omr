<script setup lang="ts">
import { ref } from 'vue';
import OmrSheetMedical from '../src/components/OmrSheetMedical.vue';
import OmrSheetMultigraphics from '../src/components/OmrSheetMultigraphics.vue';
import '../src/styles/print.css';

const which = ref<'medical' | 'multi'>('medical');
const setCode = ref('1020324');
const qrData = ref('https://exam.example.com/s/1020324');
const barcodeValue = ref('41123001');

function printSheet() {
  window.print();
}
</script>

<template>
  <div style="padding:24px;font-family:system-ui;">
    <div style="display:flex;gap:12px;align-items:center;margin-bottom:16px;">
      <select v-model="which">
        <option value="medical">Medical Admission 2024-25 (100 Q)</option>
        <option value="multi">Multigraphics Sample (180 Q)</option>
      </select>
      <template v-if="which === 'medical'">
        <label>SET CODE <input v-model="setCode" /></label>
        <label>QR <input v-model="qrData" style="width:260px;" /></label>
      </template>
      <template v-else>
        <label>Barcode <input v-model="barcodeValue" /></label>
      </template>
      <button @click="printSheet">Print</button>
    </div>

    <div style="box-shadow:0 2px 20px rgba(0,0,0,.15);display:inline-block;background:#fff;">
      <OmrSheetMedical
        v-if="which === 'medical'"
        :set-code="setCode"
        :qr-data="qrData"
      />
      <OmrSheetMultigraphics v-else :barcode-value="barcodeValue" />
    </div>
  </div>
</template>
