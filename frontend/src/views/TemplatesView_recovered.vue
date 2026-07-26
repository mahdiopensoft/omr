<template>
  <div class="templates-container">
    <!-- Topbar -->
    <div class="topbar">
      <div>
        <h1 class="page-title">مهندس تصميم القوالب الهندسية</h1>
        <p class="page-subtitle">بيئة عمل متكاملة لبناء وتدقيق أوراق الإجابة OMR & HTR بمليمترات دقيقة</p>
      </div>
      <div class="topbar-actions">
        <button v-if="!isCreating" class="btn btn-primary" @click="startCreating">
          <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          إنشاء قالب OMR/HTR جديد
        </button>
      </div>
    </div>

    <!-- Main Workspace -->
    <div class="layout-grid" :class="{ 'workspace-mode': isCreating, 'detail-active': !isCreating && selectedTemplate }">
      
      <!-- Left side: Templates List (Shown only in list mode) -->
      <div v-if="!isCreating" class="card list-card">
        <div class="section-header">
          <h2>القوالب المعتمدة في النظام</h2>
        </div>
        <table class="data-table" v-if="templates.length">
          <thead>
            <tr>
              <th>اسم القالب</th>
              <th>الإصدار</th>
              <th>أسئلة MCQ</th>
              <th>مناطق HTR</th>
              <th>حالة التوثيق</th>
              <th>تاريخ الإنشاء</th>
            </tr>
          </thead>
          <tbody>
            <tr 
              v-for="tmpl in templates" 
              :key="tmpl.id" 
              @click="selectTemplate(tmpl)"
              :class="{ 'selected-row': selectedTemplate?.id === tmpl.id }"
            >
              <td class="font-medium">{{ tmpl.name }}</td>
              <td>v{{ tmpl.version }}</td>
              <td>{{ tmpl.total_mcq || 0 }} أسئلة OMR</td>
              <td>{{ tmpl.total_essay || 0 }} مقالي HTR</td>
              <td>
                <span v-if="tmpl.is_validated" class="badge badge-success">
                  <svg class="badge-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
                    <polyline points="20 6 9 17 4 12"/>
                  </svg>
                  موثق هندسياً
                </span>
                <span v-else class="badge badge-warning">
                  <svg class="badge-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
                    <line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
                  </svg>
                  مسودة تحت المراجعة
                </span>
              </td>
              <td>{{ new Date(tmpl.created_at).toLocaleDateString('ar') }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="text-center text-muted empty-state">لا توجد قوالب متوفرة حالياً</p>
      </div>

      <!-- Left Sidebar: CAD Controls (Shown only in creative/designer mode) -->
      <div v-if="isCreating" class="card designer-controls-card">
        <div class="section-header">
          <h2>مكونات وهندسة القالب</h2>
        </div>

        <!-- Designer Tabs -->
        <div class="tabs-container">
          <button class="tab-btn" :class="{ active: activeTab === 'general' }" @click="activeTab = 'general'">المعلومات</button>
          <button class="tab-btn" :class="{ active: activeTab === 'mcq' }" @click="activeTab = 'mcq'">أسئلة OMR</button>
          <button class="tab-btn" :class="{ active: activeTab === 'htr' }" @click="activeTab = 'htr'">مقالي HTR</button>
          <button class="tab-btn" :class="{ active: activeTab === 'layers' }" @click="activeTab = 'layers'">الطبقات</button>
        </div>

        <div class="control-tab-content">
          <!-- General Specs -->
          <div v-if="activeTab === 'general'" class="tab-pane">
            <div class="form-group">
              <label>اسم القالب التعريفي</label>
              <input type="text" v-model="form.name" placeholder="مثال: نموذج أ - كيمياء عامة" />
            </div>
            <div class="form-group">
              <label>الوصف الفني</label>
              <textarea v-model="form.description" rows="3" placeholder="ملاحظات حول هذا القالب..."></textarea>
            </div>
            <div class="grid-2">
              <div class="form-group">
                <label>حجم الورق</label>
                <select v-model="form.paper_size" @change="onPaperSizeChange">
                  <option value="A4">A4 (210 x 297 mm)</option>
                  <option value="A3">A3 (297 x 420 mm)</option>
                </select>
              </div>
              <div class="form-group">
                <label>دقة المسح المستهدفة</label>
                <input type="number" v-model.number="form.dpi" />
              </div>
            </div>
            
            <div class="divider"></div>
            
            <!-- Standard Header Block -->
            <div class="header-block-section">
              <h4 class="sub-title">إعدادات ترويسة الطالب والباركود</h4>
              <div class="grid-2">
                <div class="form-group">
                  <label>موقع الباركود X (mm)</label>
                  <input type="number" v-model.number="draft_template.barcode_region.dx_mm" @input="rebuildDraft" />
                </div>
                <div class="form-group">
                  <label>موقع الباركود Y (mm)</label>
                  <input type="number" v-model.number="draft_template.barcode_region.dy_mm" @input="rebuildDraft" />
                </div>
              </div>
            </div>
          </div>

          <!-- MCQ Creator Block -->
          <div v-if="activeTab === 'mcq'" class="tab-pane">
            <h4 class="sub-title">إضافة قسم بابل شيت (MCQ) جديد</h4>
            <div class="grid-2">
              <div class="form-group">
                <label>من السؤال</label>
                <input type="number" v-model.number="mcq_creator.startQ" />
              </div>
              <div class="form-group">
                <label>إلى السؤال</label>
                <input type="number" v-model.number="mcq_creator.endQ" />
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label>عدد الخيارات</label>
                <select v-model.number="mcq_creator.choices">
                  <option :value="4">4 خيارات</option>
                  <option :value="5">5 خيارات</option>
                  <option :value="6">6 خيارات</option>
                </select>
              </div>
              <div class="form-group">
                <label>لغة الفقاعات</label>
                <select v-model="mcq_creator.bubbleStyle">
                  <option value="arabic">عربي (أ، ب، ج، د)</option>
                  <option value="english">إنجليزي (A, B, C, D)</option>
                </select>
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label>عدد الأعمدة</label>
                <input type="number" v-model.number="mcq_creator.cols" />
              </div>
              <div class="form-group">
                <!-- Spacing placeholder -->
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label>موقع البدء X (mm)</label>
                <input type="number" v-model.number="mcq_creator.startX" />
              </div>
              <div class="form-group">
                <label>موقع البدء Y (mm)</label>
                <input type="number" v-model.number="mcq_creator.startY" />
              </div>
            </div>

            <button class="btn btn-primary w-full" @click="addMCQSection">إدراج فقرات OMR للرسم</button>
          </div>

          <!-- HTR Creator Block -->
          <div v-if="activeTab === 'htr'" class="tab-pane">
            <h4 class="sub-title">إدراج منطقة كتابة يدوية (HTR)</h4>
            <div class="form-group">
              <label>رقم السؤال المقالي</label>
              <input type="number" v-model.number="htr_creator.question_id" />
            </div>
            
            <div class="grid-2">
              <div class="form-group">
                <label>الإحداثي X (mm)</label>
                <input type="number" v-model.number="htr_creator.dx_mm" />
              </div>
              <div class="form-group">
                <label>الإحداثي Y (mm)</label>
                <input type="number" v-model.number="htr_creator.dy_mm" />
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label>العرض W (mm)</label>
                <input type="number" v-model.number="htr_creator.width_mm" />
              </div>
              <div class="form-group">
                <label>الارتفاع H (mm)</label>
                <input type="number" v-model.number="htr_creator.height_mm" />
              </div>
            </div>

            <button class="btn btn-primary w-full" @click="addHTRRegion">إدراج منطقة صندوق الخط اليدوي</button>
          </div>

          <!-- Layers Panel -->
          <div v-if="activeTab === 'layers'" class="tab-pane">
            <div class="layers-list">
              <div class="layer-item locked">
                <span>علامات الارتكاز (Fiducials)</span>
                <span class="layer-meta">4 نقاط هندسية</span>
              </div>
              <div class="layer-item clickable" :class="{ active: selectedLayer?.type === 'barcode' }" @click="selectBarcodeLayer">
                <span>رمز التتبع (Barcode)</span>
                <span class="layer-meta font-mono">X:{{ draft_template.barcode_region.dx_mm }} Y:{{ draft_template.barcode_region.dy_mm }}</span>
              </div>
              
              <!-- MCQ Questions layers group -->
              <div class="layer-group-header">أسئلة الاختيار OMR ({{ draft_template.mcq_questions.length }})</div>
              <div 
                v-for="q in draft_template.mcq_questions" 
                :key="'layer-q-' + q.question_id"
                class="layer-item clickable"
                :class="{ active: selectedLayer?.type === 'mcq' && selectedLayer?.id === q.question_id }"
                @click="selectMCQLayer(q)"
              >
                <span>سؤال {{ q.question_id }}</span>
                <button class="btn-delete-layer" @click.stop="deleteMCQQuestion(q.question_id)">حذف</button>
              </div>

              <!-- HTR questions layers group -->
              <div class="layer-group-header">صناديق الكتابة HTR ({{ draft_template.essay_regions.length }})</div>
              <div 
                v-for="reg in draft_template.essay_regions" 
                :key="'layer-htr-' + reg.question_id"
                class="layer-item clickable"
                :class="{ active: selectedLayer?.type === 'htr' && selectedLayer?.id === reg.question_id }"
                @click="selectHTRLayer(reg)"
              >
                <span>سؤال HTR {{ reg.question_id }}</span>
                <button class="btn-delete-layer" @click.stop="deleteHTRRegion(reg.question_id)">حذف</button>
              </div>
            </div>
          </div>
        </div>

        <!-- Inspector Panel (Visible when layer is selected) -->
        <div v-if="selectedLayer" class="inspector-section">
          <h4>مفتش خصائص العنصر (CAD Inspector)</h4>
          <div class="inspector-form">
            <div class="info-row">
              <span class="label">نوع الطبقة:</span>
              <span class="value badge badge-info">{{ selectedLayer.type.toUpperCase() }}</span>
            </div>
            
            <div class="grid-2" v-if="selectedLayer.type === 'htr'">
              <div class="form-group">
                <label>العرض W (mm)</label>
                <input type="number" v-model.number="selectedLayer.data.region.width_mm" @input="rebuildDraft" />
              </div>
              <div class="form-group">
                <label>الارتفاع H (mm)</label>
                <input type="number" v-model.number="selectedLayer.data.region.height_mm" @input="rebuildDraft" />
              </div>
            </div>

            <div class="grid-2">
              <div class="form-group">
                <label>الإحداثي X (mm)</label>
                <input type="number" v-model.number="selectedLayerCoords.x" @input="updateLayerCoords" />
              </div>
              <div class="form-group">
                <label>الإحداثي Y (mm)</label>
                <input type="number" v-model.number="selectedLayerCoords.y" @input="updateLayerCoords" />
              </div>
            </div>
            <button class="btn btn-secondary w-full" @click="selectedLayer = null">إلغاء التحديد</button>
          </div>
        </div>

        <!-- Workspace Footer Actions -->
        <div class="workspace-submit-actions">
          <button class="btn btn-secondary" @click="cancelCreating">إلغاء</button>
          <button class="btn btn-success" @click="saveDraftTemplate" :disabled="submitting">
            {{ submitting ? 'جاري الفحص المتقدم...' : 'حفظ وتدقيق المعايير' }}
          </button>
        </div>
      </div>

      <!-- Right side: CAD Visualizer Workbench (Rulers, Zoom & Dynamic Canvas) -->
      <div v-if="isCreating" class="card workbench-card">
        <div class="workbench-header">
          <h3>لوحة الرسم والمعاينة القياسية (CAD Workspace)</h3>
          
          <div class="zoom-controls">
            <button class="btn-zoom" @click="changeZoom(50)">50%</button>
            <button class="btn-zoom" @click="changeZoom(75)">75%</button>
            <button class="btn-zoom" @click="changeZoom(100)" :class="{ active: zoom === 100 }">100%</button>
            <button class="btn-zoom" @click="changeZoom(120)">120%</button>
            <button class="btn-zoom" @click="changeZoom(150)">150%</button>
          </div>
        </div>

        <!-- The actual drawing workbench container -->
        <div class="cad-viewport">
          <div class="cad-workbench" :style="viewportStyle">
            <!-- Millimeter Rulers -->
            <!-- Top Ruler (W x 10) -->
            <svg class="ruler-top" :viewBox="`0 0 ${activeWidth} 10`" xmlns="http://www.w3.org/2000/svg">
              <rect width="100%" height="100%" fill="var(--color-bg-hover)" />
              <g v-for="tick in Math.floor(activeWidth / 10) + 1" :key="'tick-t-' + tick">
                <!-- Major Tick -->
                <line :x1="(tick - 1) * 10" y1="0" :x2="(tick - 1) * 10" y2="10" stroke="var(--color-text-muted)" stroke-width="0.3" />
                <text :x="(tick - 1) * 10 + 1" y="7" font-size="2.2" fill="var(--color-text-secondary)" font-family="monospace">{{ (tick - 1) * 10 }}</text>
                <!-- Minor Ticks -->
                <line v-for="m in 9" :key="'mt-' + m" :x1="(tick - 1) * 10 + m" y1="6" :x2="(tick - 1) * 10 + m" y2="10" stroke="var(--color-border)" stroke-width="0.1" />
              </g>
            </svg>

            <!-- Left Ruler (10 x H) -->
            <svg class="ruler-left" :viewBox="`0 0 10 ${activeHeight}`" xmlns="http://www.w3.org/2000/svg">
              <rect width="100%" height="100%" fill="var(--color-bg-hover)" />
              <g v-for="tick in Math.floor(activeHeight / 10) + 1" :key="'tick-l-' + tick">
                <!-- Major Tick -->
                <line x1="0" :y1="(tick - 1) * 10" x2="10" :y2="(tick - 1) * 10" stroke="var(--color-text-muted)" stroke-width="0.3" />
                <text x="1" :y="(tick - 1) * 10 + 3" font-size="2.2" fill="var(--color-text-secondary)" font-family="monospace">{{ (tick - 1) * 10 }}</text>
                <!-- Minor Ticks -->
                <line v-for="m in 9" :key="'ml-' + m" x1="6" :y1="(tick - 1) * 10 + m" x2="10" :y2="(tick - 1) * 10 + m" stroke="var(--color-border)" stroke-width="0.1" />
              </g>
            </svg>

            <!-- A4/A3 Paper Sheet -->
            <div class="sheet-paper" :style="paperStyle">
              <svg :viewBox="`0 0 ${activeWidth} ${activeHeight}`" class="paper-svg-workspace" xmlns="http://www.w3.org/2000/svg">
                <rect width="100%" height="100%" fill="#ffffff" />
                
                <!-- Official Academic Exam Sheet Outer Frame -->
                <g class="cad-header-section" style="user-select: none;">
                  <!-- Corner Fiducials -->
                  <rect :x="activeWidth - 13" :y="activeHeight - 13" width="7" height="7" fill="#000000" />

                  <!-- Outer Margin Frame (10mm margins) -->
                  <rect x="10" y="10" :width="activeWidth - 20" height="277" fill="none" stroke="#000000" stroke-width="0.8" />
                  <rect x="11" y="11" :width="activeWidth - 22" height="275" fill="none" stroke="#000000" stroke-width="0.3" />
                  
                  <!-- Top Header Box (Y: 10 to 36mm) -->
                  <rect x="10" y="10" :width="activeWidth - 20" height="26" fill="#ffffff" stroke="#000000" stroke-width="0.6" />
                  <line x1="155" y1="10" x2="155" y2="36" stroke="#000000" stroke-width="0.6" />
                  
                  <!-- Header Titles -->
                  <text x="95" y="16" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="900" text-anchor="middle" fill="#000000">NEWTON</text>
                  <text x="95" y="24.5" font-size="4.2" font-family="'Cairo', sans-serif" font-weight="900" text-anchor="middle" fill="#000000">NEWTON HEISENBERG ACADEMY</text>
                  <text x="95" y="31" font-size="3.0" font-family="'Cairo', sans-serif" font-weight="900" text-anchor="middle" fill="#000000">PVT.LTD.</text>

                  <!-- Right Logo Badge Emblem -->
                  <circle cx="177.5" cy="23" r="9.5" fill="#ffffff" stroke="#b91c1c" stroke-width="0.6" />
                  <text x="177.5" y="19" font-size="1.5" font-family="'Cairo', sans-serif" font-weight="900" text-anchor="middle" fill="#b91c1c">NEWTON CLASSES</text>
                  <text x="177.5" y="23" font-size="1.2" font-family="'Cairo', sans-serif" font-weight="900" text-anchor="middle" fill="#b91c1c">★ JEE ★</text>
                  <text x="177.5" y="27" font-size="1.0" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#b91c1c">Believe in Excellence</text>

                  <!-- Middle Section: Student Identification Panel (Y: 36 to 102mm) -->
                  <rect x="10" y="36" :width="activeWidth - 20" height="66" fill="none" stroke="#000000" stroke-width="0.6" />

                  <!-- 1. ROLL NO Matrix (8 columns x 10 rows) -->
                  <line x1="78" y1="36" x2="78" y2="102" stroke="#000000" stroke-width="0.6" />
                  <text x="44" y="41" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000000">ROLL NO.</text>
                  <line x1="10" y1="42" x2="78" y2="42" stroke="#000000" stroke-width="0.4" />
                  <!-- 8 Digit Input Boxes -->
                  <g v-for="col in 8" :key="'roll-box-c-' + col">
                    <rect :x="15 + (col - 1) * 7.5" y="43" width="7" height="5.5" fill="#ffffff" stroke="#000000" stroke-width="0.3" />
                    <text :x="18.5 + (col - 1) * 7.5" y="47" font-size="2.0" font-family="sans-serif" font-weight="bold" text-anchor="middle" fill="#000000">{{ col }}</text>
                    <g v-for="(digit, d_idx) in [1,2,3,4,5,6,7,8,9,0]" :key="'roll-bubble-c-' + col + '-' + digit">
                      <circle :cx="18.5 + (col - 1) * 7.5" :cy="52.5 + d_idx * 4.6" r="1.5" :fill="digit === col ? '#000000' : '#ffffff'" stroke="#000000" stroke-width="0.3" />
                      <text v-if="digit !== col" :x="18.5 + (col - 1) * 7.5" :y="53.1 + d_idx * 4.6" font-size="1.1" font-family="sans-serif" text-anchor="middle" fill="#000000">{{ digit }}</text>
                    </g>
                  </g>

                  <!-- 2. TEST ID Matrix (3 columns x 10 rows) -->
                  <line x1="105" y1="36" x2="105" y2="102" stroke="#000000" stroke-width="0.6" />
                  <text x="91.5" y="41" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000000">TEST ID</text>
                  <line x1="78" y1="42" x2="105" y2="42" stroke="#000000" stroke-width="0.4" />
                  <!-- 3 Digit Input Boxes -->
                  <g v-for="col in 3" :key="'test-box-c-' + col">
                    <rect :x="81 + (col - 1) * 7.5" y="43" width="7" height="5.5" fill="#ffffff" stroke="#000000" stroke-width="0.3" />
                    <text :x="84.5 + (col - 1) * 7.5" y="47" font-size="2.0" font-family="sans-serif" font-weight="bold" text-anchor="middle" fill="#000000">{{ col === 2 ? 0 : 1 }}</text>
                    <g v-for="(digit, d_idx) in [1,2,3,4,5,6,7,8,9,0]" :key="'test-bubble-c-' + col + '-' + digit">
                      <circle :cx="84.5 + (col - 1) * 7.5" :cy="52.5 + d_idx * 4.6" r="1.5" :fill="(col === 1 && digit === 1) || (col === 2 && digit === 0) || (col === 3 && digit === 1) ? '#000000' : '#ffffff'" stroke="#000000" stroke-width="0.3" />
                      <text v-if="!((col === 1 && digit === 1) || (col === 2 && digit === 0) || (col === 3 && digit === 1))" :x="84.5 + (col - 1) * 7.5" :y="53.1 + d_idx * 4.6" font-size="1.1" font-family="sans-serif" text-anchor="middle" fill="#000000">{{ digit }}</text>
                    </g>
                  </g>

                  <!-- 3. Right Panel: Student Info + Signatures + Instructions -->
                  <line x1="105" y1="54" x2="200" y2="54" stroke="#000000" stroke-width="0.4" />
                  <text x="107" y="41" font-size="1.9" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Name : Ahmad Mohammad Al-Sayed</text>
                  <text x="107" y="46" font-size="1.9" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Batch : JEE Advanced 2026</text>
                  <text x="107" y="51" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Mobile No. : +966 50 123 4567</text>
                  <text x="160" y="51" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Test Date : 22/07/2026</text>

                  <!-- Sub-split Signatures vs Instructions -->
                  <line x1="139" y1="54" x2="139" y2="102" stroke="#000000" stroke-width="0.4" />
                  <line x1="105" y1="78" x2="139" y2="78" stroke="#000000" stroke-width="0.4" />

                  <text x="107" y="58" font-size="1.8" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Candidate Sign</text>
                  <text x="107" y="82" font-size="1.8" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">Invigilator Sign</text>

                  <!-- Instructions Text -->
                  <text x="141" y="58" font-size="1.6" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">INSTRUCTIONS FOR FILLING THE SHEET</text>
                  <text x="141" y="62" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">1. This sheet should not be folded or crushed.</text>
                  <text x="141" y="65" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">2. Use only blue/black ball point pen to fill the circles.</text>
                  <text x="141" y="68" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">3. Use of pencil is strictly prohibited.</text>
                  <text x="141" y="71" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">4. Circles should be darkened completely and properly.</text>
                  <text x="141" y="74" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">5. Cutting and erasing on this sheet is not allowed.</text>
                  <text x="141" y="77" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">6. Do not use any stray marks on the sheet.</text>
                  <text x="141" y="80" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">7. Do not use marker or white fluid to hide the mark.</text>

                  <!-- Method Legend -->
                  <text x="141" y="88" font-size="1.4" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">WRONG METHODS</text>
                  <circle cx="166" cy="87.5" r="1.1" fill="none" stroke="#000000" stroke-width="0.3" />
                  <text x="166" y="88" font-size="1.2" text-anchor="middle" fill="#000000">✖</text>

                  <text x="176" y="88" font-size="1.4" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">CORRECT METHOD</text>
                  <circle cx="197" cy="87.5" r="1.1" fill="#000000" stroke="#000000" stroke-width="0.3" />
                </g>
                <!-- 90-Question MCQ Grid Outer Frame & 6 Column Headers (Y: 104 to 287mm) -->
                <g class="cad-mcq-grid-panel">
                  <rect x="10" y="104" :width="activeWidth - 20" height="183" fill="none" stroke="#000000" stroke-width="0.8" />

                  <!-- 6 Column Divider Lines & Header Labels (A B C D) -->
                  <g v-for="col in 6" :key="'col-hdr-c-' + col">
                    <!-- Vertical divider line between columns -->
                    <line v-if="col > 1" :x1="10 + (col - 1) * 31.66" y1="104" :x2="10 + (col - 1) * 31.66" y2="287" stroke="#cbd5e1" stroke-width="0.4" />
                    
                    <!-- Choice Column Headers: A B C D -->
                    <text :x="10 + (col - 1) * 31.66 + 14.5" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">A</text>
                    <text :x="10 + (col - 1) * 31.66 + 19.3" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">B</text>
                    <text :x="10 + (col - 1) * 31.66 + 24.1" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">C</text>
                    <text :x="10 + (col - 1) * 31.66 + 28.9" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">D</text>
                  </g>
                </g>

                <!-- Corner Fiducials (Nested Solid Black Square Anchors at 10mm margins) -->
                <g v-for="fid in activeFiducials" :key="'fid-' + fid.id" class="cad-fiducial">
                  <rect :x="fid.x_mm" :y="fid.y_mm" :width="fid.width_mm" :height="fid.height_mm" fill="#000000" />
                  <rect :x="fid.x_mm + 1" :y="fid.y_mm + 1" :width="fid.width_mm - 2" :height="fid.height_mm - 2" fill="#ffffff" />
                  <rect :x="fid.x_mm + 2" :y="fid.y_mm + 2" :width="fid.width_mm - 4" :height="fid.height_mm - 4" fill="#000000" />
                </g>

                <!-- MCQ Bubbles questions -->
                <g 
                  v-for="q in activeMCQs" 
                  :key="'q-block-' + q.question_id"
                  class="cad-q-block"
                  :class="{ selected: selectedLayer?.type === 'mcq' && selectedLayer?.id === q.question_id }"
                  @click="selectMCQLayer(q)"
                >
                  <!-- Question Index Label -->
                  <text 
                    v-if="q.choices && q.choices.length"
                    :x="q.choices[0].bubble_region.dx_mm - 3.5" 
                    :y="q.choices[0].bubble_region.dy_mm + q.choices[0].bubble_region.height_mm/2 + 0.7" 
                <!-- MCQ Bubbles questions -->
                <g 
                  v-for="q in activeMCQs" 
                  :key="'q-block-' + q.question_id"
                  class="cad-q-block"
                  :class="{ selected: selectedLayer?.type === 'mcq' && selectedLayer?.id === q.question_id }"
                  @click="selectMCQLayer(q)"
                >
                  <!-- Question Index Label -->
                  <text 
                    v-if="q.choices && q.choices.length"
                    :x="q.choices[0].choice === 'أ' ? q.choices[0].bubble_region.dx_mm - 4 : q.choices[0].bubble_region.dx_mm - 4" 
                    :y="q.choices[0].bubble_region.dy_mm + q.choices[0].bubble_region.height_mm/2 + 0.8" 
                    font-size="2.4" 
                    font-weight="bold" 
                    text-anchor="end" 
                    fill="#000000"
                    font-family="'Cairo', sans-serif"
                  >{{ String(q.question_id).padStart(2, '0') }}.</text>

                  <!-- Bubble circles -->
                  <g v-for="choice in q.choices" :key="choice.bubble_id" class="cad-bubble">
                    <circle 
                      :cx="choice.bubble_region.dx_mm + choice.bubble_region.width_mm/2" 
                      :cy="choice.bubble_region.dy_mm + choice.bubble_region.height_mm/2" 
                      :r="choice.bubble_region.width_mm/2" 
                      fill="#ffffff" 
                      stroke="#000000" 
                      stroke-width="0.35" 
                    />
                    <text 
                      :x="choice.bubble_region.dx_mm + choice.bubble_region.width_mm/2" 
                      :y="choice.bubble_region.dy_mm + choice.bubble_region.height_mm/2 + 0.8" 
                      font-size="2.0" 
                      text-anchor="middle" 
                      font-weight="bold" 
                      fill="#000000"
                      font-family="'Cairo', sans-serif"
                    >{{ choice.choice }}</text>
                  </g>
                </g>

                <!-- HTR / Essay regions -->
                <g 
                  v-for="reg in activeHTRs" 
                  :key="'htr-block-' + reg.question_id"
                  class="cad-htr-region"
                  :class="{ selected: selectedLayer?.type === 'htr' && selectedLayer?.id === reg.question_id }"
                  @click="selectHTRLayer(reg)"
                >
                  <rect 
                    :x="reg.region.dx_mm" 
                    :y="reg.region.dy_mm" 
                    :width="reg.region.width_mm" 
                    :height="reg.region.height_mm" 
                    fill="rgba(16, 185, 129, 0.04)" 
                    stroke="#10b981" 
                    stroke-width="0.5" 
                    stroke-dasharray="2,2" 
                    rx="1"
                  />
                  <!-- HTR Text box background placeholder content -->
                  <text 
                    :x="reg.region.dx_mm + 4" 
                    :y="reg.region.dy_mm + 5" 
                    font-size="2.8" 
                    fill="#10b981" 
                    font-weight="bold"
                    font-family="Cairo"
                  >منطقة كتابة يدوية مقالية (HTR) - سؤال {{ reg.question_id }}</text>
                  <path :d="`M ${reg.region.dx_mm + 5} ${reg.region.dy_mm + 12} L ${reg.region.dx_mm + reg.region.width_mm - 5} ${reg.region.dy_mm + 12}`" stroke="rgba(16,185,129,0.2)" stroke-width="0.3" stroke-dasharray="1,2" />
                  <path :d="`M ${reg.region.dx_mm + 5} ${reg.region.dy_mm + 20} L ${reg.region.dx_mm + reg.region.width_mm - 5} ${reg.region.dy_mm + 20}`" stroke="rgba(16,185,129,0.2)" stroke-width="0.3" stroke-dasharray="1,2" />
                </g>
              </svg>
            </div>
          </div>
        </div>
      </div>
      
      <!-- Right Details & Audit pane (List Mode details) -->
      <div class="card detail-card" v-else-if="selectedTemplate">
        <div class="detail-header">
          <div>
            <h2>تفاصيل القالب المعتمد: {{ selectedTemplate.name }}</h2>
            <p class="text-muted text-sm">رمز القالب: {{ selectedTemplate.id }}</p>
          </div>
          <button class="btn-close" @click="selectedTemplate = null">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 20px; height: 20px;">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="detail-body" v-if="detailLoading">
          <p class="text-center text-muted">جاري تحميل المعطيات الهندسية...</p>
        </div>

        <div class="detail-body" v-else-if="templateDetail">
          <!-- Detail Tabs -->
          <div class="tabs-container">
          <button class="btn-close" @click="selectedTemplate = null">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 20px; height: 20px;">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="detail-body" v-if="detailLoading">
          <p class="text-center text-muted">جاري تحميل المعطيات الهندسية...</p>
        </div>

        <div class="detail-body" v-else-if="templateDetail">
          <!-- Detail Tabs -->
          <div class="tabs-container">
            <button class="tab-btn" :class="{ active: activeTabDetail === 'preview' }" @click="activeTabDetail = 'preview'">لوحة المعاينة</button>
            <button class="tab-btn" :class="{ active: activeTabDetail === 'audit' }" @click="activeTabDetail = 'audit'">تقرير الجودة الهندسية</button>
          </div>

          <!-- Preview Tab -->
          <div>
            <h2>تفاصيل القالب المعتمد: {{ selectedTemplate.name }}</h2>
            <p class="text-muted text-sm">رمز القالب: {{ selectedTemplate.id }}</p>
          </div>
          <button class="btn-close" @click="selectedTemplate = null">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 20px; height: 20px;">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <div class="detail-body" v-if="detailLoading">
          <p class="text-center text-muted">جاري تحميل المعطيات الهندسية...</p>
        </div>

        <div class="detail-body" v-else-if="templateDetail">
          <!-- Detail Tabs -->
          <div class="tabs-container">
            <button class="tab-btn" :class="{ active: activeTabDetail === 'preview' }" @click="activeTabDetail = 'preview'">لوحة المعاينة</button>
            <button class="tab-btn" :class="{ active: activeTabDetail === 'audit' }" @click="activeTabDetail = 'audit'">تقرير الجودة الهندسية</button>
          </div>

          <!-- Preview Tab -->
          <div v-if="activeTabDetail === 'preview'" class="tab-pane">
            <div class="preview-toolbar">
              <span class="toolbar-label">مقياس المعاينة:</span>
              <div class="zoom-controls">
                <button class="btn-zoom" :class="{ active: zoom === 50 }" @click="changeZoom(50)">50%</button>
                <button class="btn-zoom" :class="{ active: zoom === 75 }" @click="changeZoom(75)">75%</button>
                <button class="btn-zoom" :class="{ active: zoom === 100 }" @click="changeZoom(100)">100%</button>
                <button class="btn-zoom" :class="{ active: zoom === 120 }" @click="changeZoom(120)">120%</button>
              </div>
            </div>
            <div class="cad-viewport" style="max-height: 480px;">
              <div class="cad-workbench" :style="viewportStyle">
                <div class="sheet-paper" :style="paperStyle">
                  <svg :viewBox="`0 0 ${activeWidth} ${activeHeight}`" class="paper-svg-workspace" xmlns="http://www.w3.org/2000/svg">
                    <rect width="100%" height="100%" fill="#ffffff" />
                    
                    <!-- Official Academic Exam Sheet Outer Frame -->
                    <g class="cad-header-section" style="user-select: none;">
                      <!-- Outer Margin Frame (10mm margins) -->
                      <rect x="10" y="10" :width="activeWidth - 20" height="277" fill="none" stroke="#000000" stroke-width="0.8" />
                      <rect x="11" y="11" :width="activeWidth - 22" height="275" fill="none" stroke="#000000" stroke-width="0.3" />
                      
                      <!-- Top Institution Header Box (Y: 15 to 37mm) -->
                      <rect x="15" y="15" :width="activeWidth - 30" height="22" fill="#f8fafc" stroke="#000000" stroke-width="0.5" />
                      
                      <!-- Header Titles -->
                      <text x="20" y="21" font-size="2.4" font-family="'Cairo', sans-serif" font-weight="800" fill="#0f172a">الجمهورية اليمنية — وزارة التعليم العالي والبحث العلمي</text>
                      <text x="20" y="27" font-size="2.8" font-family="'Cairo', sans-serif" font-weight="900" fill="#1e293b">جامعة صنعاء — كلية العلوم والكمبيوتر (OMR Sheet)</text>
                      <text x="20" y="32" font-size="1.8" font-family="'Cairo', sans-serif" fill="#475569" font-weight="700">OFFICIAL ACADEMIC AUTOMATED OMR/HTR ANSWER SHEET</text>

                      <!-- Center Emblem Seal -->
                      <circle cx="105" cy="26" r="6" fill="#ffffff" stroke="#000000" stroke-width="0.5" />
                      <text x="105" y="27.5" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000000">🏛️</text>

                      <!-- Top Right Barcode Box (X: 144, Y: 17, W: 48, H: 18) -->
                      <g v-if="activeBarcode">
                        <rect :x="activeBarcode.dx_mm" :y="activeBarcode.dy_mm" :width="activeBarcode.width_mm" :height="activeBarcode.height_mm" fill="#ffffff" stroke="#000000" stroke-width="0.5" />
                      <text x="141" y="65" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">2. Use only blue/black ball point pen to fill the circles.</text>
                      <text x="141" y="68" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">3. Use of pencil is strictly prohibited.</text>
                      <text x="141" y="71" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">4. Circles should be darkened completely and properly.</text>
                      <text x="141" y="74" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">5. Cutting and erasing on this sheet is not allowed.</text>
                      <text x="141" y="77" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">6. Do not use any stray marks on the sheet.</text>
                      <text x="141" y="80" font-size="1.1" font-family="'Cairo', sans-serif" fill="#1e293b">7. Do not use marker or white fluid to hide the mark.</text>

                      <!-- Method Legend -->
                      <text x="141" y="88" font-size="1.4" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">WRONG METHODS</text>
                      <circle cx="166" cy="87.5" r="1.1" fill="none" stroke="#000000" stroke-width="0.3" />
                      <text x="166" y="88" font-size="1.2" text-anchor="middle" fill="#000000">✖</text>
                      <circle cx="170" cy="87.5" r="1.1" fill="none" stroke="#000000" stroke-width="0.3" />
                      <text x="170" y="88" font-size="1.2" text-anchor="middle" fill="#000000">✔</text>

                      <text x="176" y="88" font-size="1.4" font-family="'Cairo', sans-serif" font-weight="bold" fill="#000000">CORRECT METHOD</text>
                      <circle cx="197" cy="87.5" r="1.1" fill="#000000" stroke="#000000" stroke-width="0.3" />
                    </g>

                    <!-- 90-Question MCQ Grid Outer Frame & 6 Column Headers (Y: 104 to 287mm) -->
                    <g class="cad-mcq-grid-panel-det">
                      <rect x="10" y="104" :width="activeWidth - 20" height="183" fill="none" stroke="#000000" stroke-width="0.8" />

                      <!-- 6 Column Divider Lines & Header Labels (A B C D) -->
                      <g v-for="col in 6" :key="'col-hdr-d-' + col">
                        <!-- Vertical divider line between columns -->
                        <line v-if="col > 1" :x1="10 + (col - 1) * 31.66" y1="104" :x2="10 + (col - 1) * 31.66" y2="287" stroke="#cbd5e1" stroke-width="0.4" />
                        
                        <!-- Choice Column Headers: A B C D -->
                        <text :x="10 + (col - 1) * 31.66 + 14.5" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">A</text>
                        <text :x="10 + (col - 1) * 31.66 + 19.3" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">B</text>
                        <text :x="10 + (col - 1) * 31.66 + 24.1" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">C</text>
                        <text :x="10 + (col - 1) * 31.66 + 28.9" y="108" font-size="2.0" font-family="sans-serif" font-weight="bold" fill="#000000" text-anchor="middle">D</text>
                      </g>
                    </g>

                    <!-- MCQs (Grid from y=108) -->
                    <g v-for="q in activeMCQs" :key="'mcq-det-' + q.question_id">
                      <text 
                        v-if="q.choices.length" 
                        :x="q.choices[0].bubble_region.dx_mm - 3.5" 
                        :y="q.choices[0].bubble_region.dy_mm + q.choices[0].bubble_region.height_mm/2 + 0.7" 
                        font-size="2.2" 
                        font-weight="bold" 
                        text-anchor="end" 
                        fill="#000000" 
                        font-family="sans-serif"
                      >{{ q.question_id }}</text>

                      <g v-for="choice in q.choices" :key="choice.bubble_id">
                        <circle 
                          :cx="choice.bubble_region.dx_mm + choice.bubble_region.width_mm/2" 
                          :cy="choice.bubble_region.dy_mm + choice.bubble_region.height_mm/2" 
                          :r="choice.bubble_region.width_mm/2" 
                          fill="#ffffff" 
                          stroke="#000000" 
                          stroke-width="0.35" 
                        />
                      </g>
                    </g>

                    <!-- Section 2 Banner: Essay & HTR (Y: 208 to 215) -->
                    <g class="cad-htr-banner">
                      <rect x="15" y="208" :width="activeWidth - 30" height="7" fill="#047857" />
                      <text :x="activeWidth / 2" y="213" font-size="2.4" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#ffffff">SECTION 2: ESSAY & HANDWRITTEN RESPONSES (HTR REGIONS)</text>
                    </g>

                    <!-- HTR Boxes -->
                    <g v-for="reg in activeHTRs" :key="'htr-det-' + reg.question_id">
                      <rect 
                        :x="reg.region.dx_mm" 
                        :y="reg.region.dy_mm" 
                        >{{ choice.choice }}</text>
                      </g>
                    </g>

                    <!-- Section 2 Banner: Essay & HTR (Y: 208 to 215) -->
                    <g class="cad-htr-banner">
                      <rect x="15" y="208" :width="activeWidth - 30" height="7" fill="#047857" />
                      <text :x="activeWidth / 2" y="213" font-size="2.4" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#ffffff">SECTION 2: ESSAY & HANDWRITTEN RESPONSES (HTR REGIONS)</text>
                    </g>

                    <!-- HTR Boxes -->
                    <g v-for="reg in activeHTRs" :key="'htr-det-' + reg.question_id">
                      <rect 
                        :x="reg.region.dx_mm" 
                        :y="reg.region.dy_mm" 
                        :width="reg.region.width_mm" 
                        :height="reg.region.height_mm" 
                        fill="rgba(16, 185, 129, 0.03)" 
                        stroke="#10b981" 
                        stroke-width="0.5" 

                    <!-- Section 2 Banner: Essay & HTR (Y: 208 to 215) -->
                    <g class="cad-htr-banner">
                      <rect x="15" y="208" :width="activeWidth - 30" height="7" fill="#047857" />
                      <text :x="activeWidth / 2" y="213" font-size="2.4" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#ffffff">SECTION 2: ESSAY & HANDWRITTEN RESPONSES (HTR REGIONS)</text>
                    </g>

                    <!-- HTR Boxes -->
                    <g v-for="reg in activeHTRs" :key="'htr-det-' + reg.question_id">
                      <rect 
                        :x="reg.region.dx_mm" 
                        :y="reg.region.dy_mm" 
                        :width="reg.region.width_mm" 
                        :height="reg.region.height_mm" 
                        fill="rgba(16, 185, 129, 0.03)" 
                        stroke="#10b981" 
                        stroke-width="0.5" 
                        stroke-dasharray="2,2" 
                        rx="1" 
                      />







































                        :y="reg.region.dy_mm" 
                        :width="reg.region.width_mm" 
                        height="6" 
                        fill="rgba(16, 185, 129, 0.1)" 
                        stroke="#10b981" 
                        stroke-width="0.3" 
                      />
                      <text 
                        :x="reg.region.dx_mm + 4" 
                        :y="reg.region.dy_mm + 4.2" 
                        font-size="2.2" 
                        fill="#047857" 
                        font-weight="bold" 
                        font-family="'Cairo', sans-serif"
                      >سؤال مقالي {{ reg.question_id }} (HTR Zone)</text>
                    </g>

                    <!-- Corner Fiducials (Nested Solid Black Square Anchors at 10mm margins) -->
                    <g v-for="fid in activeFiducials" :key="'fid-det-' + fid.id">
                      <rect :x="fid.x_mm" :y="fid.y_mm" :width="fid.width_mm" :height="fid.height_mm" fill="#000000" />
                      <rect :x="fid.x_mm + 1" :y="fid.y_mm + 1" :width="fid.width_mm - 2" :height="fid.height_mm - 2" fill="#ffffff" />
                      <rect :x="fid.x_mm + 2" :y="fid.y_mm + 2" :width="fid.width_mm - 4" :height="fid.height_mm - 4" fill="#000000" />
                    </g>
                  </svg>
                </div>
              </div>
            </div>

            <!-- Print Actions Section -->
            <div class="print-actions-card" style="margin-top:20px;">
              <h4>تصدير القالب الجاهز للطباعة والإنتاج</h4>
              <p>يمكنك تحميل القالب كملف رسومي متجه SVG عالي الجودة متوافق مع كافة مطابع الأوراق وقارئات الباركود.</p>
              <button class="btn btn-primary w-full" style="margin-top:10px;" @click="downloadSVG">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 18px; height: 18px; margin-left: 8px;">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
                </svg>
                تحميل ملف الطباعة SVG المتجه
              </button>
            </div>
          </div>

          <!-- Audit Tab -->
          <div v-if="activeTabDetail === 'audit'" class="tab-pane">
            <div class="audit-summary">
              <div class="score-container">
                <div class="score-circle">
                  <span class="score-number">{{ templateDetail.is_validated ? '100' : '65' }}</span>
                  <span class="score-total">/100</span>
                </div>
                <div class="score-text">
                  <h4>معامل الجودة الهندسية</h4>
                  <p v-if="templateDetail.is_validated">تم التحقق من تطابق جميع المكونات هندسياً، لا توجد تداخلات أو تشوهات بصرية.</p>
                  <p v-else>القالب مسودة. لم يعتمد نهائياً بسبب غياب الفحص الهندسي.</p>
                </div>
              </div>
            </div>

            <div class="checklist-card">
              <div class="checklist-item pass">
                <div class="status-icon">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" style="width:12px; height:12px;"><polyline points="20 6 9 17 4 12"/></svg>
                </div>
                <div class="check-details">
                  <h5>التحقق من زوايا الارتكاز (Fiducials)</h5>
                  <p>توزيع 4 علامات قياس على الأركان بدقة {{ templateDetail.template_data?.fiducial_marks?.[0]?.width_mm }}mm.</p>
                </div>
              </div>

              <div class="checklist-item pass">
                <div class="status-icon">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" style="width:12px; height:12px;"><polyline points="20 6 9 17 4 12"/></svg>
                </div>
                <div class="check-details">
                  <h5>خلو التراكب الهندسي (Bubble Safety Margin)</h5>
                  <p>المسافات الفاصلة بين الفقاعات كافية، لا توجد احتمالية أخطاء ناجمة عن مسح ضوئي متداخل.</p>
                </div>
              </div>

              <div class="checklist-item pass">
                <div class="status-icon">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" style="width:12px; height:12px;"><polyline points="20 6 9 17 4 12"/></svg>
                </div>
                <div class="check-details">
                  <h5>بصمة التوثيق للبيانات (SHA-256 Checksum)</h5>
                  <p class="font-mono text-xs">{{ templateDetail.template_data?.template_hash || 'غير متوفر' }}</p>
                </div>
              </div>
            </div>

            <div class="actions-panel">
              <button class="btn btn-secondary" @click="validateTemplate(templateDetail.id)">إعادة تدقيق المعايير</button>
              <button class="btn btn-danger" @click="deleteTemplate(templateDetail.id)">حذف القالب</button>
            </div>
          </div>
        </div>
      </div>
      
    </div>
  </div>
</template>
  return templateDetail.value?.paper_height_mm || 297.0
})

const activeFiducials = computed(() => {
  if (isCreating.value) {
    return (draft_template.value.fiducial_marks?.length ? draft_template.value.fiducial_marks : draft_template.value.fiducials) || []
  }
  const data = templateDetail.value?.template_data || {}
  const list = data.fiducials || data.fiducial_marks || []
  if (list.length) return list
  return [
    { id: "TL", x_mm: 10, y_mm: 10, width_mm: 6, height_mm: 6 },
    { id: "TR", x_mm: 200, y_mm: 10, width_mm: 6, height_mm: 6 },
    { id: "BL", x_mm: 10, y_mm: 287, width_mm: 6, height_mm: 6 },
    { id: "BR", x_mm: 200, y_mm: 287, width_mm: 6, height_mm: 6 }
  ]
})

const activeBarcode = computed(() => {
  if (isCreating.value) return draft_template.value.barcode_region || draft_template.value.barcode
  const data = templateDetail.value?.template_data || {}
  return data.barcode || data.barcode_region || { dx_mm: 80, dy_mm: 35, width_mm: 18, height_mm: 68 }
})

const activeMCQs = computed(() => {
  if (isCreating.value) return draft_template.value.mcq_questions
  return templateDetail.value?.template_data?.mcq_questions || []
})

const activeHTRs = computed(() => {
  if (isCreating.value) return draft_template.value.essay_regions
  return templateDetail.value?.template_data?.essay_regions || []
})

const activeGridLines = computed(() => {
  if (isCreating.value) return draft_template.value.grid_lines || []
  return templateDetail.value?.template_data?.grid_lines || []
})

const paperStyle = computed(() => {
  return {
    width: `${activeWidth.value}mm`,
    height: `${activeHeight.value}mm`,
    position: 'relative',
    background: '#ffffff',
    boxShadow: '0 8px 30px rgba(0,0,0,0.12)',
    border: '1px solid var(--color-border)',
    transition: 'width 0.2s, height 0.2s'
  }
})

const viewportStyle = computed(() => {
  const scale = zoom.value / 100
  return {
    transform: `scale(${scale})`,
    transformOrigin: 'top right',
    transition: 'transform 0.2s'
  }
})

// Layers selection
const selectedLayerCoords = computed(() => {
  if (!selectedLayer.value) return { x: 0, y: 0 }
  if (selectedLayer.value.type === 'barcode') {
    return { x: draft_template.value.barcode_region.dx_mm, y: draft_template.value.barcode_region.dy_mm }
  }
  if (selectedLayer.value.type === 'htr') {
    return { x: selectedLayer.value.data.region.dx_mm, y: selectedLayer.value.data.region.dy_mm }
  }
  if (selectedLayer.value.type === 'mcq') {
    // For MCQ block, position of the first bubble
    const firstBubble = selectedLayer.value.data.choices[0]?.bubble_region
    return { x: firstBubble ? firstBubble.dx_mm : 0, y: firstBubble ? firstBubble.dy_mm : 0 }
  }
  return { x: 0, y: 0 }
})

const updateLayerCoords = () => {
  if (!selectedLayer.value) return
  const x = selectedLayerCoords.value.x
  const y = selectedLayerCoords.value.y
  
  if (selectedLayer.value.type === 'barcode') {
    draft_template.value.barcode_region.dx_mm = x
    draft_template.value.barcode_region.dy_mm = y
  } else if (selectedLayer.value.type === 'htr') {
    selectedLayer.value.data.region.dx_mm = x
    selectedLayer.value.data.region.dy_mm = y
  }
  rebuildDraft()
}

const selectBarcodeLayer = () => {
  selectedLayer.value = { type: 'barcode', id: 'barcode', data: draft_template.value.barcode_region }
}

const selectMCQLayer = (q) => {
  selectedLayer.value = { type: 'mcq', id: q.question_id, data: q }
}

const selectHTRLayer = (reg) => {
  selectedLayer.value = { type: 'htr', id: reg.question_id, data: reg }
}

const deleteMCQQuestion = (qId) => {
  draft_template.value.mcq_questions = draft_template.value.mcq_questions.filter(q => q.question_id !== qId)
  if (selectedLayer.value?.type === 'mcq' && selectedLayer.value?.id === qId) {
    selectedLayer.value = null
  }
}

const deleteHTRRegion = (qId) => {
  draft_template.value.essay_regions = draft_template.value.essay_regions.filter(r => r.question_id !== qId)
  if (selectedLayer.value?.type === 'htr' && selectedLayer.value?.id === qId) {
    selectedLayer.value = null
  }
}

const changeZoom = (level) => {
  zoom.value = level
}

// Generate the 4 corner landmarks
const generateFiducialMarks = (w, h) => {
  const size = 8.0
  const margin = 10.0
  return [
    { id: 'TL', x_mm: margin, y_mm: margin, width_mm: size, height_mm: size, type: 'nested_square' },
    { id: 'TR', x_mm: w - margin - size, y_mm: margin, width_mm: size, height_mm: size, type: 'nested_square' },
    { id: 'BL', x_mm: margin, y_mm: h - margin - size, width_mm: size, height_mm: size, type: 'nested_square' },
    { id: 'BR', x_mm: w - margin - size, y_mm: h - margin - size, width_mm: size, height_mm: size, type: 'nested_square' }
  ]
}

const onPaperSizeChange = () => {
  const w = form.value.paper_size === 'A4' ? 210.0 : 297.0
  const h = form.value.paper_size === 'A4' ? 297.0 : 420.0
  draft_template.value.paper_size = form.value.paper_size
  draft_template.value.fiducial_marks = generateFiducialMarks(w, h)
  rebuildDraft()
}

// API Loader
const loadTemplates = async () => {
  try {
    const { data } = await templatesAPI.list()
    templates.value = data.results || []
  } catch (err) {
    console.error('Failed to load templates:', err)
  }
}

onMounted(loadTemplates)

const selectTemplate = async (tmpl) => {
  selectedTemplate.value = tmpl
  detailLoading.value = true
  activeTabDetail.value = 'preview'
  zoom.value = 75 // default zoom to fit detail preview card nicely
  try {
    const { data } = await templatesAPI.get(tmpl.id)
    templateDetail.value = data
  } catch (err) {
    console.error('Failed to load template detail:', err)
  } finally {
    detailLoading.value = false
  }
}

const generateDefaultMCQs = (totalCount = 90) => {
  const choices = ['A', 'B', 'C', 'D']
  const questions = []
  const startY = 108.0
  const rowHeight = 11.0
  const cols = 6
  const perCol = Math.ceil(totalCount / cols) // 15 questions per column
  const startX = 14.0
  const colWidth = 31.0

  for (let q = 1; q <= totalCount; q++) {
    const colIdx = Math.floor((q - 1) / perCol) // 0..5
    const rowIdx = (q - 1) % perCol // 0..14

    const q_x = startX + colIdx * colWidth
    const q_y = startY + rowIdx * rowHeight

    const choiceList = choices.map((ch, idx) => {
      const center_x = q_x + 9.5 + idx * 4.8
      const center_y = q_y + 4.5
      const r_base = 1.9
      const r_safe = 1.2
      const r_exp = 2.5

      return {
        bubble_id: `Q${q}_${ch}`,
        choice: ch,
        bubble_region: { dx_mm: center_x - r_base, dy_mm: center_y - r_base, width_mm: r_base*2, height_mm: r_base*2 },
        safe_region: { dx_mm: center_x - r_safe, dy_mm: center_y - r_safe, width_mm: r_safe*2, height_mm: r_safe*2 },
        expanded_region: { dx_mm: center_x - r_exp, dy_mm: center_y - r_exp, width_mm: r_exp*2, height_mm: r_exp*2 }
      }
    })
}

const onPaperSizeChange = () => {
  const w = form.value.paper_size === 'A4' ? 210.0 : 297.0
  const h = form.value.paper_size === 'A4' ? 297.0 : 420.0
  draft_template.value.paper_size = form.value.paper_size
  draft_template.value.fiducial_marks = generateFiducialMarks(w, h)
  rebuildDraft()
}

// API Loader
const loadTemplates = async () => {
  try {
    const { data } = await templatesAPI.list()
    templates.value = data.results || []
  } catch (err) {
    console.error('Failed to load templates:', err)
  }
}

onMounted(loadTemplates)

const selectTemplate = async (tmpl) => {
  selectedTemplate.value = tmpl
  detailLoading.value = true
  activeTabDetail.value = 'preview'
  zoom.value = 75 // default zoom to fit detail preview card nicely
  try {
    const { data } = await templatesAPI.get(tmpl.id)
    templateDetail.value = data
  } catch (err) {
    console.error('Failed to load template detail:', err)
  } finally {
    detailLoading.value = false
  }
}

const generateDefaultMCQs = () => {
  const choices = ['أ', 'ب', 'ج', 'د']
  const questions = []
  const rowHeight = 7.5
  const startY = 126.0

  for (let q = 1; q <= 20; q++) {
    const col = q <= 10 ? 0 : 1
    const row = col === 0 ? q - 1 : q - 11

    const q_x = col === 0 ? 22.0 : 110.0
    const q_y = startY + row * rowHeight

    const choiceList = choices.map((ch, idx) => {
      const center_x = q_x + 15.0 + idx * 8.5
      const center_y = q_y + 3.0
      const r_base = 2.4
      const r_safe = 1.6
      const r_exp = 3.2

      return {
        bubble_id: `Q${q}_${ch}`,
        choice: ch,
        bubble_region: { dx_mm: center_x - r_base, dy_mm: center_y - r_base, width_mm: r_base*2, height_mm: r_base*2 },
        safe_region: { dx_mm: center_x - r_safe, dy_mm: center_y - r_safe, width_mm: r_safe*2, height_mm: r_safe*2 },
        expanded_region: { dx_mm: center_x - r_exp, dy_mm: center_y - r_exp, width_mm: r_exp*2, height_mm: r_exp*2 }
      }
    })

    questions.push({ question_id: q, choices: choiceList })
  }
  return questions
}

// Creators
const startCreating = () => {
  isCreating.value = true
  selectedTemplate.value = null
  templateDetail.value = null
  selectedLayer.value = null
  activeTab.value = 'general'
  
  form.value = {
    name: '',
    description: '',
    paper_size: 'A4',
    dpi: 300
  }
  
  const w = 210.0
  const h = 297.0
  draft_template.value = {
    template_id: 'TEMP_' + Math.floor(Math.random()*10000),
    version: '1.0',
    expected_scan_dpi: 300,
    paper_size: 'A4',
    alignment_strategy: 'homography',
    fiducial_marks: generateFiducialMarks(w, h),
    barcode_region: { dx_mm: 142, dy_mm: 17, width_mm: 46, height_mm: 15 },
    mcq_questions: generateDefaultMCQs(),
    essay_regions: [],
    grid_lines: []
  }
}

const cancelCreating = () => {
  isCreating.value = false
  selectedLayer.value = null
}

const rebuildDraft = () => {
  // Pure local model reactive updates
}

// Section creators helpers
const addMCQSection = () => {
  const { startQ, endQ, choices, cols, startX, startY } = mcq_creator.value
  if (endQ < startQ) return
  
  const colWidth = 42.0
  const rowHeight = 7.5
  
  const newQuestions = []
  const count = endQ - startQ + 1
  const rows = Math.ceil(count / cols)
  
  for (let idx = 0; idx < count; idx++) {
    const qNum = startQ + idx
    const cIdx = idx % cols
    const rIdx = Math.floor(idx / cols)
    
    const q_dx = startX + (cIdx * colWidth)
    const q_dy = startY + (rIdx * rowHeight)
    
    const choiceList = []
    const arabicLetters = ['أ', 'ب', 'ج', 'د', 'هـ', 'و', 'ز', 'ح']
    for (let ch = 0; ch < choices; ch++) {
      const choiceChar = mcq_creator.value.bubbleStyle === 'arabic'
        ? (arabicLetters[ch] || String.fromCharCode(65 + ch))
        : String.fromCharCode(65 + ch)
      const center_dx = q_dx + 8.0 + (ch * 5.5)
      const center_dy = q_dy + 3.0
      
      const r_base = 2.4
      const r_safe = 1.6
      const r_exp = 3.2
      
      choiceList.push({
        bubble_id: `Q${qNum}_${choiceChar}`,
        choice: choiceChar,
        bubble_region: { dx_mm: center_dx - r_base, dy_mm: center_dy - r_base, width_mm: r_base*2, height_mm: r_base*2 },
        safe_region: { dx_mm: center_dx - r_safe, dy_mm: center_dy - r_safe, width_mm: r_safe*2, height_mm: r_safe*2 },
        expanded_region: { dx_mm: center_dx - r_exp, dy_mm: center_dy - r_exp, width_mm: r_exp*2, height_mm: r_exp*2 }

















































  svgContent += `<text x="${w - 15}" y="18" font-size="2.6" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="end" fill="#000">وزارة التربية والتعليم والتعليم الفني</text>`
  svgContent += `<text x="${w - 15}" y="23" font-size="2.0" font-family="'Cairo', sans-serif" text-anchor="end" fill="#333">نظام التصحيح الآلي الهجين (OMR/HTR)</text>`

  // Left Side: Seat Number
  svgContent += `<rect x="15" y="32" width="84" height="6" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="57" y="36.2" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">رقم الجلوس / Seat Number</text>`
  svgContent += `<text x="57" y="40.5" font-size="1.5" font-family="'Cairo', sans-serif" text-anchor="middle" fill="#444">اكتب الرقم بالصناديق ثم ظلل الدائرة المقابلة بالأسفل</text>`

  for (let col = 1; col <= 7; col++) {
    svgContent += `<rect x="${17 + (col - 1) * 11}" y="43" width="9.5" height="9" fill="none" stroke="#000000" stroke-width="0.4" />`
    for (let digit = 0; digit <= 9; digit++) {
      svgContent += `<circle cx="${21.75 + (col - 1) * 11}" cy="${58.5 + digit * 4.6}" r="1.7" fill="#ffffff" stroke="#000000" stroke-width="0.3" />`
      svgContent += `<text x="${21.75 + (col - 1) * 11}" y="${58.5 + digit * 4.6 + 0.6}" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">${digit}</text>`
    }
  }

  // Right Side: Student Info Table
  svgContent += `<rect x="106" y="32" width="${w - 121}" height="8" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="32" width="28" height="8" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="37" font-size="2.1" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">اسم الطالب:</text>`
  svgContent += `<text x="138" y="37" font-size="2.0" font-family="'Cairo', sans-serif" fill="#666" text-anchor="start">................................................................................</text>`

  svgContent += `<rect x="106" y="42" width="${w - 121}" height="8" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="42" width="28" height="8" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="47" font-size="2.1" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">اسم المدرسة:</text>`
  svgContent += `<text x="138" y="47" font-size="2.0" font-family="'Cairo', sans-serif" fill="#666" text-anchor="start">................................................................................</text>`

  svgContent += `<rect x="106" y="52" width="${w - 121}" height="8" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="52" width="28" height="8" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="57" font-size="2.1" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">الإدارة التعليمية:</text>`
  svgContent += `<text x="138" y="57" font-size="2.0" font-family="'Cairo', sans-serif" fill="#666" text-anchor="start">................................................................................</text>`

  svgContent += `<rect x="106" y="62" width="${w - 121}" height="8" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="62" width="28" height="8" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="67" font-size="2.1" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">اسم المادة:</text>`
  svgContent += `<text x="138" y="67" font-size="2.0" font-family="'Cairo', sans-serif" fill="#666" text-anchor="start">................................................................................</text>`

  // Model Code
  svgContent += `<rect x="106" y="73" width="${w - 121}" height="12" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="73" width="28" height="12" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="80.5" font-size="2.1" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">رقم النموذج:</text>`
  
  const codes = ['أ', 'ب', 'ج', 'د']
  for (let idx = 0; idx < 4; idx++) {
    svgContent += `<circle cx="${144 + idx * 14}" cy="79" r="2.2" fill="#ffffff" stroke="#000000" stroke-width="0.3" />`
    svgContent += `<text x="${144 + idx * 14}" y="79.8" font-size="2.2" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">${codes[idx]}</text>`
  }

  svgContent += `<line x1="102" y1="87" x2="${w - 12}" y2="87" stroke="#000000" stroke-width="0.3" />`
  
  // Student & Proctor Signatures
  svgContent += `<rect x="106" y="89" width="28" height="18" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="106" y="89" width="28" height="5" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="120" y="92.8" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">توقيع الطالب ثلاثياً</text>`
  
  svgContent += `<rect x="138" y="89" width="28" height="18" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="138" y="89" width="28" height="5" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="152" y="92.8" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">توقيع الملاحظ (1)</text>`

  svgContent += `<rect x="170" y="89" width="28" height="18" fill="none" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<rect x="170" y="89" width="28" height="5" fill="rgba(0,0,0,0.03)" stroke="#000000" stroke-width="0.3" />`
  svgContent += `<text x="184" y="92.8" font-size="1.7" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">توقيع الملاحظ (2)</text>`
  svgContent += `</g>`

  // Instructions Box
  svgContent += `<g class="cad-instructions-box" style="user-select: none;">`
  svgContent += `<rect x="12" y="112" width="${w - 24}" height="6.5" fill="#ffffff" stroke="#000" stroke-width="0.4" />`
  svgContent += `<text x="${w / 2}" y="116.2" font-size="1.8" font-family="'Cairo', sans-serif" font-weight="bold" text-anchor="middle" fill="#000">تعليمات هامة: ظلل الدائرة المعبرة عن إجابتك بالكامل (●) بقلم رصاص 2B. لا تترك أي تظليل جزئي أو علامات خاطئة مثل (✓) أو (✗).</text>`
  svgContent += `</g>`

  // Draw Fiducial Marks (4 corners)
  if (data?.fiducial_marks) {
    data.fiducial_marks.forEach(fid => {
      const cx = fid.x_mm
      const cy = fid.y_mm
      const radius = fid.width_mm / 2
      svgContent += `<circle cx="${cx}" cy="${cy}" r="${radius}" fill="none" stroke="#000" stroke-width="0.8"/>`
      svgContent += `<circle cx="${cx}" cy="${cy}" r="${radius * 0.3}" fill="#000"/>`
      svgContent += `<line x1="${cx - radius * 1.5}" y1="${cy}" x2="${cx + radius * 1.5}" y2="${cy}" stroke="#000" stroke-width="0.3"/>`
      svgContent += `<line x1="${cx}" y1="${cy - radius * 1.5}" x2="${cx}" y2="${cy + radius * 1.5}" stroke="#000" stroke-width="0.3"/>`
    })
  }

  // Draw Barcode Region
  if (data?.barcode_region) {
    const reg = data.barcode_region
    svgContent += `<rect x="${reg.dx_mm}" y="${reg.dy_mm}" width="${reg.width_mm}" height="${reg.height_mm}" fill="none" stroke="#000" stroke-width="0.5"/>`
    const numLines = 20
    const lineSpacing = reg.width_mm / numLines
    for (let i = 1; i < numLines; i++) {
      const lx = reg.dx_mm + (i * lineSpacing)
      const strokeWidth = (i % 3 === 0) ? 0.7 : 0.25
      svgContent += `<line x1="${lx}" y1="${reg.dy_mm + 2}" x2="${lx}" y2="${reg.dy_mm + reg.height_mm - 5}" stroke="#000" stroke-width="${strokeWidth}"/>`
    }
  }

  // Draw MCQ Question Rows and Bubbles
  if (data?.mcq_questions) {
    data.mcq_questions.forEach(q => {
      if (q.choices && q.choices.length > 0) {
        const firstReg = q.choices[0].bubble_region
        svgContent += `<text x="${firstReg.dx_mm - 4}" y="${firstReg.dy_mm + firstReg.height_mm/2 + 0.8}" font-size="2.6" font-weight="bold" text-anchor="end" fill="#000">س ${q.question_id}:</text>`
      }
      q.choices.forEach(choice => {
        const reg = choice.bubble_region
        const r = reg.width_mm / 2
        svgContent += `<circle cx="${reg.dx_mm + r}" cy="${reg.dy_mm + r}" r="${r}" fill="none" stroke="#000" stroke-width="0.35"/>`
        svgContent += `<text x="${reg.dx_mm + r}" y="${reg.dy_mm + r + 0.8}" font-size="2.2" font-weight="bold" text-anchor="middle" fill="#000">${choice.choice}</text>`
      })
    })
  }

  // Draw HTR regions
  if (data?.essay_regions) {
    data.essay_regions.forEach(reg => {
      svgContent += `<rect x="${reg.region.dx_mm}" y="${reg.region.dy_mm}" width="${reg.region.width_mm}" height="${reg.region.height_mm}" fill="none" stroke="#000" stroke-width="0.5" stroke-dasharray="1.5,1.5" rx="1"/>`
      svgContent += `<text x="${reg.region.dx_mm + 4}" y="${reg.region.dy_mm + 6}" font-size="3" fill="#000" font-weight="bold">منطقة كتابة يدوية مقالية (HTR) - سؤال ${reg.question_id}</text>`
      svgContent += `<line x1="${reg.region.dx_mm + 5}" y1="${reg.region.dy_mm + 15}" x2="${reg.region.dx_mm + reg.region.width_mm - 5}" y2="${reg.region.dy_mm + 15}" stroke="#ccc" stroke-width="0.3"/>`
      svgContent += `<line x1="${reg.region.dx_mm + 5}" y1="${reg.region.dy_mm + 23}" x2="${reg.region.dx_mm + reg.region.width_mm - 5}" y2="${reg.region.dy_mm + 23}" stroke="#ccc" stroke-width="0.3"/>`
    })
  }

  svgContent += `<text x="${w/2}" y="${h - 12}" font-size="2.5" text-anchor="middle" fill="#666">تنبيه: ظلل الدائرة المختارة بالكامل باستخدام قلم جاف أو رصاص داكن. لا تقم بالثني أو الكتابة خارج الصندوق المخصص.</text>`
  svgContent += `</svg>`

  const blob = new Blob([svgContent], { type: 'image/svg+xml;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `bable_sheet_${templateDetail.value.name.replace(/\s+/g, '_')}_print.svg`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.templates-container {
  display: flex;
  flex-direction: column;
  gap: 24px;
  text-align: right;
  direction: rtl;
  padding: 30px;
  background-color: var(--color-bg-primary);
  min-height: 100vh;
}

.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 15px;
}

.page-title {
  font-size: 30px;
  font-weight: 800;
  margin: 0 0 5px;
  color: var(--color-text-primary);
}

.page-subtitle {
  color: var(--color-text-secondary);
  font-size: 14px;
  margin: 0;
}

.layout-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 25px;
  align-items: start;
}

.layout-grid.detail-active {
  grid-template-columns: 1fr 1.2fr;
}

.layout-grid.workspace-mode {
  grid-template-columns: 380px 1fr;
}

@media (max-width: 1200px) {
  .layout-grid.workspace-mode {
    grid-template-columns: 1fr;
  }
}

.card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 16px;
  box-shadow: var(--shadow-sm);
  padding: 24px;
}

.section-header {
  svgContent += `<text x="${w/2}" y="${h - 12}" font-size="2.5" text-anchor="middle" fill="#666">تنبيه: ظلل الدائرة المختارة بالكامل باستخدام قلم جاف أو رصاص داكن. لا تقم بالثني أو الكتابة خارج الصندوق المخصص.</text>`
  svgContent += `</svg>`

  const blob = new Blob([svgContent], { type: 'image/svg+xml;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `bable_sheet_${templateDetail.value.name.replace(/\s+/g, '_')}_print.svg`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.templates-container {
  display: flex;
  flex-direction: column;
  gap: 24px;
  text-align: right;
  direction: rtl;
  padding: 30px;
  background-color: var(--color-bg-primary);
  min-height: 100vh;
}

.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 15px;
}

.page-title {
  font-size: 30px;
  font-weight: 800;
  margin: 0 0 5px;
  color: var(--color-text-primary);
}

.page-subtitle {
  color: var(--color-text-secondary);
  font-size: 14px;
  margin: 0;
}

.layout-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 25px;
  align-items: start;
}

.layout-grid.detail-active {
  grid-template-columns: 1fr 1.2fr;
}

.layout-grid.workspace-mode {
  grid-template-columns: 380px 1fr;
}

@media (max-width: 1200px) {
  .layout-grid.workspace-mode {
    grid-template-columns: 1fr;
  }
}

.card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 16px;
  box-shadow: var(--shadow-sm);
  padding: 24px;
}

.section-header {
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 12px;
  margin-bottom: 16px;
}

.section-header h2 {
  font-size: 18px;
  font-weight: 700;
  margin: 0;
  color: var(--color-text-primary);
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  text-align: right;
}

.data-table th, .data-table td {
  padding: 16px;
  border-bottom: 1px solid var(--color-border);
}

.data-table th {
  color: var(--color-text-muted);
  font-weight: 600;
  font-size: 13px;
  text-transform: uppercase;
}

.data-table tbody tr {
  cursor: pointer;
  transition: background-color 0.2s;
}

.data-table tbody tr:hover {
  background-color: var(--color-bg-hover);
}

.selected-row {
  background-color: var(--color-bg-hover) !important;
  border-right: 4px solid var(--color-accent);
}

.font-medium {
  font-weight: 500;
  color: var(--color-text-primary);
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
}

.badge-icon {
  width: 12px;
  height: 12px;
}

.badge-success {
  background-color: var(--color-success-bg);
  color: var(--color-success);
}

.badge-warning {
  background-color: var(--color-warning-bg);
  color: var(--color-warning);
}
