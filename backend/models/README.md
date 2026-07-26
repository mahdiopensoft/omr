# النماذج المحلية — Arabic Document Intelligence Platform

## التحميل غداً — أوامر مباشرة

### 1. sherif1313/v3 (أهم نموذج — HTR)
```bash
# التحميل الكامل (7.16 GB) — مباشرة إلى المجلد المحلي
cd /home/mahdi/Desktop/project_compny/system_platform/backend/models/sherif1313-v3

# الطريقة 1: huggingface-cli (أفضل — يدعم الاستكمال)
huggingface-cli download sherif1313/Arabic-English-handwritten-OCR-v3 \
  --local-dir . \
  --local-dir-use-symlinks False

# الطريقة 2: git lfs (بديل)
# git lfs install
# git clone https://huggingface.co/sherif1313/Arabic-English-handwritten-OCR-v3 .
```
**الملفات المتوقعة بعد التحميل:**
```
sherif1313-v3/
├── config.json
├── generation_config.json
├── model-00001-of-00002.safetensors  (4.65 GB)
├── model-00002-of-00002.safetensors  (2.51 GB)
├── model.safetensors.index.json
├── preprocessor_config.json
├── tokenizer.json
├── tokenizer_config.json
├── vocab.json
├── merges.txt
├── special_tokens_map.json
├── added_tokens.json
└── video_preprocessor_config.json
```

### 2. PaddleOCR v5 (Detection — DBNet)
```bash
cd /home/mahdi/Desktop/project_compny/system_platform/backend/models/paddleocr-v5

# Server Detection model
huggingface-cli download PaddlePaddle/PP-OCRv5_server_det \
  --local-dir ./server_det \
  --local-dir-use-symlinks False

# Mobile Recognition model
huggingface-cli download PaddlePaddle/en_PP-OCRv5_mobile_rec \
  --local-dir ./mobile_rec \
  --local-dir-use-symlinks False
```

### 3. CRAFT (Detection — بديل)
```bash
cd /home/mahdi/Desktop/project_compny/system_platform/backend/models/craft

# تحميل الأوزان مباشرة
wget https://drive.google.com/uc?id=1Jk4eGD7crsqCCg9C9VjCLkMN3ze8kutZ \
  -O craft_mlt_25k.pth
```

## بعد التحميل — تحقق
```bash
# تأكد من الأحجام
du -sh models/sherif1313-v3/    # المتوقع: ~7.2 GB
du -sh models/paddleocr-v5/     # المتوقع: ~250 MB
du -sh models/craft/            # المتوقع: ~83 MB
```
