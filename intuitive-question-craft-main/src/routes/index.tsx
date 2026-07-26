import { createFileRoute } from "@tanstack/react-router";
import OMRSheet from "@/components/OMRSheet";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "OMR Sheet Template | Smart Grading System" },
      { name: "description", content: "Professional printable OMR answer sheet template with 180 questions, roll number grid, and exam metadata fields." },
      { property: "og:title", content: "OMR Sheet Template" },
      { property: "og:description", content: "Professional printable OMR answer sheet template with 180 questions." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Index,
});

function Index() {
  return (
    <div className="min-h-screen bg-muted/40 py-6 print:m-0 print:bg-white print:p-0">
      <div className="mx-auto max-w-[900px] px-4 print:max-w-none print:px-0">
        <div className="mb-4 flex items-center justify-between print:hidden">
          <div>
            <h1 className="text-lg font-semibold">قالب ورقة الإجابة (OMR)</h1>
            <p className="text-sm text-muted-foreground">جاهز للطباعة — A4 بدون هوامش زائدة</p>
          </div>
          <button
            onClick={() => window.print()}
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            طباعة
          </button>
        </div>
        <OMRSheet />
      </div>
    </div>
  );
}
