import { useState, useEffect } from "react";
import { Languages, UploadCloud, FileText, ShieldCheck, ArrowLeftRight, Globe2, AlertTriangle, Wifi, WifiOff } from "lucide-react";

const languages = [
  ["ar", "العربية"], ["en", "English"], ["fr", "Français"], ["de", "Deutsch"],
  ["es", "Español"], ["it", "Italiano"], ["tr", "Türkçe"], ["ur", "اردو"],
  ["hi", "हिन्दी"], ["zh", "中文"], ["ja", "日本語"], ["ru", "Русский"]
];
const accepted = ".docx,.pdf,.txt,.md,.csv,.tsv,.xlsx,.pptx,.html,.htm,.rtf,.odt,.json,.xml,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp";
const DB_NAME = "oxford-gulf-offline";
const STORE = "pending-documents";

function openQueueDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: "id" });
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}
async function queueDocument(file, source, target) {
  const db = await openQueueDB();
  const item = { id: crypto.randomUUID(), file, filename: file.name, source, target, createdAt: Date.now() };
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).put(item);
    tx.oncomplete = resolve;
    tx.onerror = () => reject(tx.error);
  });
  db.close();
  return item;
}
async function getQueuedDocuments() {
  const db = await openQueueDB();
  const items = await new Promise((resolve, reject) => {
    const request = db.transaction(STORE).objectStore(STORE).getAll();
    request.onsuccess = () => resolve(request.result || []);
    request.onerror = () => reject(request.error);
  });
  db.close();
  return items;
}
async function removeQueuedDocument(id) {
  const db = await openQueueDB();
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).delete(id);
    tx.oncomplete = resolve;
    tx.onerror = () => reject(tx.error);
  });
  db.close();
}
function downloadWord(blob, filename = "oxford-gulf-translation.docx") {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export default function App() {
  const [file, setFile] = useState(null);
  const API = import.meta.env.VITE_API_URL || "https://oxford-gulf-translator-api.onrender.com";
  const [authMode, setAuthMode] = useState("checking");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [token, setToken] = useState(() => localStorage.getItem("ogt_token") || "");
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [queueCount, setQueueCount] = useState(0);
  const [syncing, setSyncing] = useState(false);
  const [source, setSource] = useState("auto");
  const [target, setTarget] = useState("ar");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [demo, setDemo] = useState(false);
  const [installingModel, setInstallingModel] = useState(false);

  async function refreshQueueCount() {
    try { setQueueCount((await getQueuedDocuments()).length); } catch { setQueueCount(0); }
  }

  useEffect(() => {
    const online = () => setIsOnline(true);
    const offline = () => setIsOnline(false);
    window.addEventListener("online", online);
    window.addEventListener("offline", offline);
    refreshQueueCount();
    fetch(API + "/api/auth/status").then(r => r.json()).then(s => setAuthMode(token ? "ready" : s.setup_required ? "setup" : "login"))
      .catch(() => setAuthMode(token ? "ready" : "offline"));
    return () => { window.removeEventListener("online", online); window.removeEventListener("offline", offline); };
  }, []);

  async function authenticate(e) {
    e.preventDefault(); setAuthError("");
    try {
      const r = await fetch(API + (authMode === "setup" ? "/api/auth/setup" : "/api/auth/login"), {
        method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({username,password})
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || "تعذر تسجيل الدخول");
      localStorage.setItem("ogt_token", d.access_token);
      setToken(d.access_token); setAuthMode("ready"); setPassword("");
    } catch (err) { setAuthError(err.message || "تعذر الاتصال بالخادم."); }
  }

  async function installLanguageModel() {
    if (source === "auto") { setMessage("اختر لغة المصدر يدوياً أولاً لتثبيت حزمة اللغات."); return; }
    if (source === target) { setMessage("اختر لغتين مختلفتين."); return; }
    setInstallingModel(true); setMessage("");
    try {
      const body = new FormData(); body.append("source_language", source); body.append("target_language", target);
      const response = await fetch(API + "/api/languages/install", { method: "POST", headers: { Authorization: "Bearer " + token }, body });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "تعذر تثبيت حزمة اللغة.");
      setMessage("تم تثبيت حزمة الترجمة " + source + " ← " + target + " على الخادم. يمكنك الآن ترجمة المستندات بهذا الاتجاه.");
    } catch (err) { setMessage(err.message || "تعذر تثبيت حزمة اللغة."); }
    finally { setInstallingModel(false); }
  }

  async function saveForLater() {
    try {
      await queueDocument(file, source, target);
      await refreshQueueCount();
      setMessage("لا يوجد اتصال بالإنترنت. تم حفظ المستند على هذا الجهاز وسيتم إرساله تلقائياً عند عودة الاتصال.");
    } catch {
      setMessage("تعذر حفظ المستند محلياً. تحقق من مساحة التخزين في الجهاز.");
    }
  }

  async function submit(e) {
    e.preventDefault();
    if (!file) return setMessage("يرجى اختيار مستند أولاً.");
    setBusy(true); setMessage(""); setDemo(false);
    if (!navigator.onLine) {
      await saveForLater();
      setBusy(false);
      return;
    }
    const body = new FormData();
    body.append("file", file); body.append("source_language", source); body.append("target_language", target);
    try {
      const response = await fetch(API + "/api/translate", { method: "POST", headers: { Authorization: "Bearer " + token }, body });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || "تعذرت معالجة الملف.");
      }
      const isDemo = response.headers.get("X-Demo-Mode") === "true";
      setDemo(isDemo);
      downloadWord(await response.blob());
      setMessage(isDemo ? "تم استخراج المحتوى وإنشاء ملف Word تجريبي؛ لم تُنفّذ ترجمة فعلية لأن محرك الترجمة غير مربوط." : "اكتملت الترجمة وتم تنزيل ملف Word.");
    } catch (err) {
      if (!navigator.onLine || err instanceof TypeError) await saveForLater();
      else setMessage(err.message);
    } finally { setBusy(false); }
  }

  useEffect(() => {
    if (!isOnline || authMode !== "ready" || !token || syncing) return;
    let cancelled = false;
    async function syncQueue() {
      const items = await getQueuedDocuments().catch(() => []);
      if (!items.length || cancelled) return;
      setSyncing(true);
      let completed = 0;
      for (const item of items) {
        if (cancelled || !navigator.onLine) break;
        const body = new FormData();
        body.append("file", item.file, item.filename);
        body.append("source_language", item.source);
        body.append("target_language", item.target);
        try {
          const response = await fetch(API + "/api/translate", { method: "POST", headers: { Authorization: "Bearer " + token }, body });
          if (!response.ok) break;
          const blob = await response.blob();
          downloadWord(blob, "oxford-gulf-" + item.filename.replace(/\.[^.]+$/, "") + "-translation.docx");
          await removeQueuedDocument(item.id);
          completed++;
        } catch { break; }
      }
      if (!cancelled) {
        await refreshQueueCount();
        if (completed) setMessage("تمت مزامنة " + completed + " مستند/مستندات محفوظة دون اتصال وتنزيل ملفات Word.");
        setSyncing(false);
      }
    }
    syncQueue();
    return () => { cancelled = true; };
  }, [isOnline, authMode, token, queueCount]);

  if (authMode !== "ready") return <main className="shell"><section className="workspace auth-panel"><div className="brand-mark"><Languages size={25}/></div><h1>OXFORD GULF</h1><h2>{authMode === "setup" ? "إنشاء حساب المالك الأول" : authMode === "offline" ? "يلزم الاتصال الأول بالخادم" : authMode === "checking" ? "جارٍ التحقق..." : "تسجيل الدخول"}</h2><p>{authMode === "setup" ? "أنشئ اسم المستخدم وكلمة مرور قوية لا تقل عن 12 حرفاً." : "سجّل الدخول أول مرة أثناء الاتصال بالإنترنت. بعد ذلك يمكنك فتح مساحة العمل دون اتصال."}</p>{authMode === "offline" ? <p>اتصل بالإنترنت لإعداد الحساب الأول أو تسجيل الدخول لأول مرة.</p> : authMode !== "checking" && <form onSubmit={authenticate}><input className="auth-input" placeholder="اسم المستخدم" value={username} onChange={e=>setUsername(e.target.value)} minLength={3} required/><input className="auth-input" type="password" placeholder="كلمة المرور (12 حرفاً على الأقل)" value={password} onChange={e=>setPassword(e.target.value)} minLength={12} required/><button className="primary"> {authMode === "setup" ? "إنشاء الحساب والدخول" : "دخول"}</button>{authError && <div className="notice warning">{authError}</div>}</form>}</section></main>;

  return <main className="shell">
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Languages size={25}/></div><div><strong>OXFORD GULF</strong><span>DOCUMENT TRANSLATION</span></div></div>
      <div className="top-meta"><span className="secure"><ShieldCheck size={15}/> مساحة عمل للمستندات</span><button className="version" onClick={()=>{localStorage.removeItem("ogt_token");setToken("");setAuthMode("login");}}>تسجيل الخروج</button></div>
    </header>
    <div className={isOnline ? "notice connection" : "notice warning connection"}>{isOnline ? <Wifi size={16}/> : <WifiOff size={16}/>} {isOnline ? "متصل بالإنترنت" : "وضع عدم الاتصال — يتم حفظ المستندات محلياً"}{queueCount > 0 && " · مستندات بانتظار المزامنة: " + queueCount}{syncing && " · جارٍ رفع الملفات المحفوظة..."}</div>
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
          <span>{file ? (file.size / 1024 / 1024).toFixed(2) + " MB · جاهز للمعالجة" : "Word · PDF (حتى الممسوح ضوئياً) · الصور · Excel · PowerPoint · TXT · CSV · HTML · RTF · ODT · JSON · XML · الحد الأقصى 20 MB"}</span>
        </label>
        <div className="language-row">
          <div className="field"><label>لغة المستند الأصلي</label><select value={source} onChange={e=>setSource(e.target.value)}><option value="auto">اكتشاف تلقائي</option>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
          <div className="swap"><ArrowLeftRight size={18}/></div>
          <div className="field"><label>الترجمة إلى</label><select value={target} onChange={e=>setTarget(e.target.value)}>{languages.map(([v,n])=><option key={v} value={v}>{n}</option>)}</select></div>
        </div>
        <button type="button" className="model-install" onClick={installLanguageModel} disabled={installingModel || !isOnline || source === "auto" || source === target}>{installingModel ? "جارٍ تنزيل وتثبيت نموذج الترجمة..." : "تثبيت حزمة اللغات المختارة على الخادم"}</button>
        <button className="primary" disabled={busy || !file}><Languages size={18}/>{busy ? "جارٍ تجهيز المستند..." : isOnline ? "معالجة المستند إلى Word" : "حفظ المستند للمزامنة عند الاتصال"}</button>
        {message && <div className={demo ? "notice warning" : "notice"}><AlertTriangle size={17}/>{message}</div>}
      </form>
    </section>
    <section className="assurance">
      <div><ShieldCheck/><strong>خصوصية المستندات</strong><span>المستندات المنتظرة تحفظ محلياً على هذا الجهاز حتى المزامنة.</span></div>
      <div><FileText/><strong>ملف Word الناتج</strong><span>يتم تنزيل النتيجة بصيغة DOCX قابلة للتحرير عند الاتصال بالخادم.</span></div>
      <div><Globe2/><strong>صيغ متعددة</strong><span>استخراج النص من المستندات والجداول والعروض.</span></div>
    </section>
    <footer><span>© 2026 Oxford Gulf Translator</span><span><AlertTriangle size={13}/> الترجمة الفعلية دون إنترنت تتطلب محرك ترجمة محلياً؛ وOCR مدمج لملفات PDF المصورة والصور.</span></footer>
  </main>;
}
