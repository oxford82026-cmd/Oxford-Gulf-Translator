import { useState } from "react";
import { Languages, UploadCloud, FileText, ShieldCheck, ArrowLeftRight, Download, Globe2, AlertTriangle } from "lucide-react";

const languages = [
  ["ar", "العربية"], ["en", "English"], ["fr", "Français"], ["de", "Deutsch"],
  ["es", "Español"], ["it", "Italiano"], ["tr", "Türkçe"], ["ur", "اردو"],
  ["hi", "हिन्दी"], ["zh", "中文"], ["ja", "日本語"], ["ru", "Русский"]
];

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
      setMessage(isDemo ? "تم إنشاء ملف تجريبي فقط؛ لم تُنفّذ ترجمة فعلية." : "اكتملت المعالجة وتم تنزيل الملف.");
    } catch (err) { setMessage(err.message); }
    finally { setBusy(false); }
  }

  return <main className="shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Languages size={25}/></div><div><strong>OXFORD GULF</strong><span>DOCUMENT TRANSLATION</span></div></div>
      <div className="top-meta"><span className="secure"><ShieldCheck size={15}/> مساحة عمل للمستندات</span><span className="version">الإصدار 0.1.0</span></div>
    </header>
    <section className="hero">
      <div className="eyebrow"><Globe2 size={15}/> MULTILINGUAL DOCUMENT WORKSPACE</div>
      <h1>ترجمة مستنداتك، <em>باحترافية ووضوح.</em></h1>
      <p>مساحة عمل موحدة لمعالجة المستندات متعددة اللغات، مع دعم العربية واللغات العالمية.</p>
    </section>
    <section className="workspace">
      <div className="section-heading"><div><span className="step">01</span><div><h2>إعداد الترجمة</h2><p>اختر المستند واللغات المطلوبة</p></div></div><span className="supported">DOCX · PDF</span></div>
      <form onSubmit={submit}>
        <label className="upload-zone">
          <input type="file" accept=".docx,.pdf" onChange={e => {setFile(e.target.files?.[0] || null);setMessage("");}} />
          <div className="upload-icon"><UploadCloud size={27}/></div>
          <strong>{file ? file.name : "اسحب المستند إلى هنا أو اضغط للاختيار"}</strong>
          <span>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · جاهز للمعالجة` : "الصيغ المدعومة حالياً: Word وPDF النصي · الحد الأقصى 20 MB"}</span>
        </label>
        <div className="language-row">
          <div className="field"><label>لغة المستند الأصلي</label><select value={source} onChange={e=>setSource(e.target.value)}><option value="auto">اكتشاف تلقائي</option>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
          <div className="swap"><ArrowLeftRight size={18}/></div>
          <div className="field"><label>الترجمة إلى</label><select value={target} onChange={e=>setTarget(e.target.value)}>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
        </div>
        <button className="primary" disabled={busy || !file}><Languages size={18}/>{busy ? "جارٍ تجهيز المستند..." : "بدء معالجة المستند"}</button>
        {message && <div className={demo ? "notice warning" : "notice"}><AlertTriangle size={17}/>{message}</div>}
      </form>
    </section>
    <section className="assurance">
      <div><ShieldCheck/><strong>خصوصية المستندات</strong><span>المعالجة الحالية لا تحفظ الملفات على الخادم.</span></div>
      <div><FileText/><strong>معالجة المستندات</strong><span>استخراج النص وإنشاء ملف Word ناتج.</span></div>
      <div><Globe2/><strong>لغات متعددة</strong><span>واجهة أولية قابلة لإضافة مزودي ترجمة.</span></div>
    </section>
    <footer><span>© 2026 Oxford Gulf Translator</span><span><AlertTriangle size={13}/> الترجمة الآلية ليست ترجمة قانونية معتمدة.</span></footer>
  </main>;
}
