import { useState } from "react";
import { Languages, UploadCloud, FileText, ShieldCheck, ArrowLeftRight, Globe2, AlertTriangle } from "lucide-react";

const languages = [
  ["ar", "العربية"], ["en", "English"], ["fr", "Français"], ["de", "Deutsch"],
  ["es", "Español"], ["it", "Italiano"], ["tr", "Türkçe"], ["ur", "اردو"],
  ["hi", "हिन्दी"], ["zh", "中文"], ["ja", "日本語"], ["ru", "Русский"]
];
const accepted = ".docx,.pdf,.txt,.md,.csv,.tsv,.xlsx,.pptx,.html,.htm,.rtf,.odt,.json,.xml";

export default function App() {
  const [file, setFile] = useState(null);
  const [source, setSource] = useState("auto");
  const [target, setTarget] = useState("ar");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [demo, setDemo] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!file) return setMessage("يرجى اختيار مستند أولاً.");
    setBusy(true); setMessage(""); setDemo(false);
    const body = new FormData();
    body.append("file", file);
    body.append("source_language", source);
    body.append("target_language", target);
    try {
      const response = await fetch("http://localhost:8000/api/translate", { method: "POST", body });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || "تعذرت معالجة الملف.");
      }
      const isDemo = response.headers.get("X-Demo-Mode") === "true";
      setDemo(isDemo);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "oxford-gulf-translation.docx"; a.click();
      URL.revokeObjectURL(url);
      setMessage(isDemo ? "تم استخراج المحتوى وإنشاء ملف Word تجريبي؛ لم تُنفّذ ترجمة فعلية لأن محرك الترجمة غير مربوط." : "اكتملت الترجمة وتم تنزيل ملف Word.");
    } catch (err) { setMessage(err.message); }
    finally { setBusy(false); }
  }

  return <main className="shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Languages size={25}/></div><div><strong>OXFORD GULF</strong><span>DOCUMENT TRANSLATION</span></div></div>
      <div className="top-meta"><span className="secure"><ShieldCheck size={15}/> مساحة عمل للمستندات</span><span className="version">الإصدار 0.2.0</span></div>
    </header>
    <section className="hero">
      <div className="eyebrow"><Globe2 size={15}/> MULTILINGUAL DOCUMENT WORKSPACE</div>
      <h1>ترجمة مستنداتك، <em>باحترافية ووضوح.</em></h1>
      <p>ارفع المستند بصيغته الأصلية واستلم المحتوى الناتج في ملف Word قابل للتحرير.</p>
    </section>
    <section className="workspace">
      <div className="section-heading"><div><span className="step">01</span><div><h2>إعداد الترجمة</h2><p>اختر أي صيغة مدعومة وحدد اللغات المطلوبة</p></div></div><span className="supported">WORD OUTPUT</span></div>
      <form onSubmit={submit}>
        <label className="upload-zone">
          <input type="file" accept={accepted} onChange={e => {setFile(e.target.files?.[0] || null);setMessage("");}} />
          <div className="upload-icon"><UploadCloud size={27}/></div>
          <strong>{file ? file.name : "اسحب المستند إلى هنا أو اضغط للاختيار"}</strong>
          <span>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · جاهز للمعالجة` : "Word · PDF · Excel · PowerPoint · TXT · CSV · HTML · RTF · ODT · JSON · XML · الحد الأقصى 20 MB"}</span>
        </label>
        <div className="language-row">
          <div className="field"><label>لغة المستند الأصلي</label><select value={source} onChange={e=>setSource(e.target.value)}><option value="auto">اكتشاف تلقائي</option>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
          <div className="swap"><ArrowLeftRight size={18}/></div>
          <div className="field"><label>الترجمة إلى</label><select value={target} onChange={e=>setTarget(e.target.value)}>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
        </div>
        <button className="primary" disabled={busy || !file}><Languages size={18}/>{busy ? "جارٍ استخراج المحتوى وتجهيز Word..." : "استخراج المحتوى إلى Word"}</button>
        {message && <div className={demo ? "notice warning" : "notice"}><AlertTriangle size={17}/>{message}</div>}
      </form>
    </section>
    <section className="assurance">
      <div><ShieldCheck/><strong>خصوصية المستندات</strong><span>المعالجة الحالية لا تحفظ الملفات على الخادم.</span></div>
      <div><FileText/><strong>ملف Word الناتج</strong><span>يتم تنزيل النتيجة بصيغة DOCX قابلة للتحرير.</span></div>
      <div><Globe2/><strong>صيغ متعددة</strong><span>استخراج النص من المستندات والجداول والعروض.</span></div>
    </section>
    <footer><span>© 2026 Oxford Gulf Translator</span><span><AlertTriangle size={13}/> ملفات PDF المصورة تحتاج OCR، والترجمة الآلية ليست معتمدة قانونياً.</span></footer>
  </main>;
}
