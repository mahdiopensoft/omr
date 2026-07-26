/**
 * Professional OMR Answer Sheet
 * Combines the Multigraphics layout with elements from the Medical Admission
 * sample: Roll No + Reg No bubble grids, SET CODE digit boxes, barcode + QR
 * placeholders, and a clean 4-column response grid. Optimized for A4 printing.
 */

const PINK = "#e5127d";
const PINK_SOFT = "#fde7f1";
const INK = "#1a1a1a";

function Bubble({ letter, size = 13 }: { letter: string; size?: number }) {
  return (
    <span
      className="inline-flex items-center justify-center rounded-full border font-semibold leading-none"
      style={{
        width: size,
        height: size,
        fontSize: size - 5,
        borderColor: PINK,
        color: PINK,
      }}
    >
      {letter}
    </span>
  );
}

function DigitBubble({ n }: { n: number }) {
  return (
    <span
      className="mx-auto flex h-[15px] w-[15px] items-center justify-center rounded-full border text-[8.5px] font-semibold leading-none"
      style={{ borderColor: PINK, color: PINK }}
    >
      {n}
    </span>
  );
}

function TimingMarks() {
  return (
    <div className="flex flex-col justify-between py-1">
      {Array.from({ length: 60 }).map((_, i) => (
        <div key={i} className="h-[5px] w-[8px]" style={{ background: INK }} />
      ))}
    </div>
  );
}

function ResponseColumn({ start, end }: { start: number; end: number }) {
  const rows: number[] = [];
  for (let n = start; n <= end; n++) rows.push(n);
  return (
    <div className="flex flex-col border" style={{ borderColor: PINK }}>
      <div
        className="grid grid-cols-[26px_1fr] text-[10px] font-bold"
        style={{ background: PINK_SOFT, color: PINK, borderBottom: `1px solid ${PINK}` }}
      >
        <div className="py-[3px] text-center" style={{ borderRight: `1px solid ${PINK}` }}>
          Q.No
        </div>
        <div className="py-[3px] text-center">Answer</div>
      </div>
      <div className="divide-y" style={{ borderColor: PINK }}>
        {rows.map((n, idx) => (
          <div
            key={n}
            className="grid grid-cols-[26px_1fr] items-center"
            style={{
              background: idx % 2 === 0 ? "#fff" : PINK_SOFT,
              borderColor: PINK,
            }}
          >
            <div
              className="py-[2px] text-center text-[10px] font-bold"
              style={{ color: INK, borderRight: `1px solid ${PINK}` }}
            >
              {n}
            </div>
            <div className="flex items-center justify-around py-[2px]">
              <Bubble letter="A" />
              <Bubble letter="B" />
              <Bubble letter="C" />
              <Bubble letter="D" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function NumberGrid({ label, digits = 6 }: { label: string; digits?: number }) {
  return (
    <div className="border" style={{ borderColor: PINK }}>
      <div
        className="py-[3px] text-center text-[10px] font-bold"
        style={{ background: PINK_SOFT, color: PINK, borderBottom: `1px solid ${PINK}` }}
      >
        {label}
      </div>
      <div className="p-[3px]">
        <div
          className="grid gap-[3px]"
          style={{ gridTemplateColumns: `repeat(${digits}, 1fr)` }}
        >
          {Array.from({ length: digits }).map((_, i) => (
            <div
              key={`box-${i}`}
              className="h-[16px] border"
              style={{ borderColor: PINK }}
            />
          ))}
          {Array.from({ length: 10 }).flatMap((_, d) =>
            Array.from({ length: digits }).map((_, c) => (
              <DigitBubble key={`d-${d}-${c}`} n={d} />
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function DottedLine() {
  return (
    <div
      className="h-[12px] border-b border-dashed"
      style={{ borderColor: PINK }}
    />
  );
}

function QRPlaceholder() {
  const cells = 11;
  return (
    <div
      className="grid gap-[1px] bg-white p-[2px]"
      style={{
        gridTemplateColumns: `repeat(${cells}, 1fr)`,
        width: 60,
        height: 60,
        border: `1px solid ${INK}`,
      }}
    >
      {Array.from({ length: cells * cells }).map((_, i) => {
        const r = Math.floor(i / cells);
        const c = i % cells;
        const corner =
          (r < 3 && c < 3) ||
          (r < 3 && c > cells - 4) ||
          (r > cells - 4 && c < 3);
        const on = corner ? (r + c) % 2 === 0 || (r === 1 && c === 1) : (i * 7) % 3 === 0;
        return (
          <div key={i} style={{ background: on ? INK : "transparent" }} />
        );
      })}
    </div>
  );
}

export default function OMRSheet() {
  return (
    <>
      <style>{`
        @page { size: A4; margin: 0; }
        @media print {
          html, body { margin: 0; padding: 0; background: #fff; }
        }
      `}</style>
      <div
        dir="ltr"
        className="omr-sheet mx-auto bg-white text-black shadow-sm print:shadow-none"
        style={{
          width: "210mm",
          minHeight: "297mm",
          padding: "5mm 4mm",
          boxSizing: "border-box",
        }}
      >
        <div className="flex gap-[6px]">
          <TimingMarks />

          <div className="flex min-w-0 flex-1 flex-col gap-[6px]">
            {/* HEADER */}
            <div
              className="flex items-center gap-3 border px-2 py-1"
              style={{ borderColor: PINK }}
            >
              <div
                className="flex h-[50px] w-[64px] flex-col items-center justify-center rounded border"
                style={{ borderColor: PINK, color: PINK }}
              >
                <span className="text-[20px] font-black leading-none">MG</span>
                <span className="text-[6.5px] leading-tight">Multigraphics</span>
              </div>
              <div className="flex-1 text-center">
                <div
                  className="text-[22px] font-black leading-none tracking-tight"
                  style={{ color: PINK }}
                >
                  MULTIGRAPHICS GROUP
                </div>
                <div className="mt-[2px] text-[8.5px]" style={{ color: PINK }}>
                  A-86, DDA SHEDS, OKHLA INDUSTRIAL AREA PHASE-2 · New Delhi 110020 · +91 9811211828
                </div>
                <div
                  className="mt-1 inline-block px-3 py-[1px] text-[11px] font-bold"
                  style={{ background: PINK_SOFT, color: PINK, border: `1px solid ${PINK}` }}
                >
                  OMR ANSWER SHEET · 2024-25
                </div>
              </div>
              <QRPlaceholder />
            </div>

            {/* INSTRUCTIONS + LEGEND */}
            <div
              className="grid grid-cols-[1fr_190px] gap-[6px] border p-[6px] text-[8.5px]"
              style={{ borderColor: PINK }}
            >
              <div>
                <div className="mb-1 font-bold underline" style={{ color: PINK }}>
                  Instructions
                </div>
                <ol className="grid list-inside list-decimal grid-cols-2 gap-x-3 gap-y-[2px]">
                  <li>Use Blue/Black fine tip ball point pen only.</li>
                  <li>Darken the appropriate oval completely as shown.</li>
                  <li>Do not make any stray marks on this sheet.</li>
                  <li>Do not fold, crumple, or tear the response sheet.</li>
                  <li>Fill Roll No., Reg No. and SET CODE carefully.</li>
                  <li>Rough work must be done on the question paper only.</li>
                </ol>
              </div>
              <div className="text-[8px]">
                {[
                  { label: "Correct Method", mark: "filled" },
                  { label: "Wrong Method", mark: "check" },
                  { label: "Wrong Method", mark: "cross" },
                  { label: "Wrong Method", mark: "slash" },
                ].map((row, i) => (
                  <div key={i} className="mb-[2px] flex items-center justify-between">
                    <span style={{ color: PINK }}>{row.label}</span>
                    <span className="flex gap-[2px]">
                      {["A", "B", "C", "D"].map((L) => {
                        const isB = L === "B";
                        return (
                          <span
                            key={L}
                            className="relative inline-flex h-[12px] w-[12px] items-center justify-center rounded-full border text-[7px] font-bold"
                            style={{
                              borderColor: PINK,
                              color: PINK,
                              background: row.mark === "filled" && isB ? PINK : "transparent",
                            }}
                          >
                            <span style={{ color: row.mark === "filled" && isB ? "#fff" : PINK }}>
                              {L}
                            </span>
                            {isB && row.mark === "check" && (
                              <span className="absolute -top-1 text-[10px] font-bold" style={{ color: PINK }}>✓</span>
                            )}
                            {isB && row.mark === "cross" && (
                              <span className="absolute text-[10px] font-bold" style={{ color: PINK }}>✗</span>
                            )}
                            {isB && row.mark === "slash" && (
                              <span className="absolute text-[10px] font-bold" style={{ color: PINK }}>/</span>
                            )}
                          </span>
                        );
                      })}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* IDENTITY ROW: Roll No | Middle info | Reg No */}
            <div className="grid grid-cols-[150px_1fr_150px] gap-[6px]">
              <NumberGrid label="Roll No." digits={6} />

              <div className="flex flex-col gap-[6px]">
                {/* Student name */}
                <div className="border p-[6px]" style={{ borderColor: PINK }}>
                  <div className="text-[10px] font-bold">
                    Student's Name:
                    <span className="ml-1 inline-block w-[82%] align-middle">
                      <DottedLine />
                    </span>
                  </div>
                </div>

                {/* SET CODE + Barcode */}
                <div
                  className="grid grid-cols-[1fr_130px] gap-[6px] border p-[6px]"
                  style={{ borderColor: PINK }}
                >
                  <div>
                    <div className="text-center text-[10px] font-bold" style={{ color: PINK }}>
                      SET CODE
                    </div>
                    <div className="mt-1 flex justify-center gap-[3px]">
                      {["1", "0", "2", "0", "3", "2", "4"].map((v, i) => (
                        <span
                          key={i}
                          className="flex h-[20px] w-[20px] items-center justify-center border text-[12px] font-bold"
                          style={{ borderColor: INK, background: "#fff" }}
                        >
                          {v}
                        </span>
                      ))}
                      {Array.from({ length: 2 }).map((_, i) => (
                        <span
                          key={`e-${i}`}
                          className="h-[20px] w-[20px] border"
                          style={{ borderColor: INK }}
                        />
                      ))}
                    </div>
                    <div className="mt-2 grid grid-cols-4 gap-[3px]">
                      {["P", "Q", "R", "S"].map((L) => (
                        <div
                          key={L}
                          className="flex items-center justify-between border px-[4px] py-[1px] text-[9px] font-bold"
                          style={{ borderColor: PINK, color: PINK, background: PINK_SOFT }}
                        >
                          <span>{L}</span>
                          <span
                            className="inline-block h-[10px] w-[10px] rounded-full border"
                            style={{ borderColor: PINK }}
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col items-center justify-center">
                    <div className="text-center text-[9px] font-bold" style={{ color: PINK }}>
                      Answer Sheet Code
                    </div>
                    <div className="mt-1 flex h-[38px] w-full items-center justify-center gap-[1px]">
                      {Array.from({ length: 32 }).map((_, i) => (
                        <div
                          key={i}
                          style={{
                            background: INK,
                            width: `${1 + (i % 3)}px`,
                            height: "100%",
                          }}
                        />
                      ))}
                    </div>
                    <div className="mt-[2px] text-[8px] tracking-widest">41123001</div>
                  </div>
                </div>

                {/* Exam name / date / class */}
                <div className="grid grid-cols-[1fr_120px_120px] gap-[6px]">
                  <div className="border p-[6px]" style={{ borderColor: PINK }}>
                    <div className="text-[10px] font-bold" style={{ color: PINK }}>
                      Name of Exam
                    </div>
                    <div className="mt-1 space-y-[6px]">
                      <DottedLine />
                      <DottedLine />
                    </div>
                    <div className="mt-1 text-[9px] font-bold">Batch / Time</div>
                    <div className="mt-1"><DottedLine /></div>
                  </div>
                  <div className="border p-[6px]" style={{ borderColor: PINK }}>
                    <div className="text-center text-[10px] font-bold" style={{ color: PINK }}>
                      Date of Exam
                    </div>
                    <div className="mt-1 grid grid-cols-3 gap-1 text-center text-[9px] font-bold">
                      <div>DD</div><div>MM</div><div>YY</div>
                      <div className="h-[20px] border" style={{ borderColor: PINK }} />
                      <div className="h-[20px] border" style={{ borderColor: PINK }} />
                      <div className="h-[20px] border" style={{ borderColor: PINK }} />
                    </div>
                  </div>
                  <div className="border p-[6px]" style={{ borderColor: PINK }}>
                    <div className="text-center text-[10px] font-bold" style={{ color: PINK }}>
                      Class
                    </div>
                    <div className="mt-1 space-y-[2px] text-[9px]">
                      {["XI Class", "XII Class", "NEET/CET", "Repeater"].map((c) => (
                        <div
                          key={c}
                          className="flex items-center justify-between px-1 py-[1px]"
                          style={{ background: PINK_SOFT }}
                        >
                          <span style={{ color: PINK }}>{c}</span>
                          <span
                            className="inline-block h-[10px] w-[10px] rounded-full border"
                            style={{ borderColor: PINK }}
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <NumberGrid label="Reg No." digits={6} />
            </div>

            {/* RESPONSES 180 = 4 x 45 */}
            <div className="grid grid-cols-4 gap-[6px]">
              <ResponseColumn start={1} end={45} />
              <ResponseColumn start={46} end={90} />
              <ResponseColumn start={91} end={135} />
              <ResponseColumn start={136} end={180} />
            </div>

            {/* Signatures */}
            <div className="grid grid-cols-3 gap-[6px]">
              <div className="border p-[6px] text-[10px] font-bold" style={{ borderColor: PINK }}>
                Student's Signature
                <div className="h-[26px]" />
              </div>
              <div className="border p-[6px] text-[10px] font-bold" style={{ borderColor: PINK }}>
                Invigilator's Name & Sign
                <div className="h-[26px]" />
              </div>
              <div className="border p-[6px] text-[10px] font-bold" style={{ borderColor: PINK }}>
                Examiner's Sign
                <div className="h-[26px]" />
              </div>
            </div>

            <div className="mt-[2px] text-center text-[8px]" style={{ color: PINK }}>
              Tech Support: smart-grading-system · Do not write anything outside the designated boxes.
            </div>
          </div>

          <TimingMarks />
        </div>
      </div>
    </>
  );
}
