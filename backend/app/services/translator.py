from dataclasses import dataclass
import os
import re

@dataclass
class TranslationResult:
    text: str
    provider: str
    is_demo: bool = False


class TranslationModelMissing(RuntimeError):
    pass


def _normalise_language(code: str) -> str:
    code = (code or "").strip().lower().replace("_", "-")
    if code in {"zh-cn", "zh-tw", "zh-hans", "zh-hant"}:
        return "zh"
    return code.split("-")[0]


class ArgosTranslator:
    """Local neural translation using installed Argos language packages. Models must be installed first."""

    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        try:
            import argostranslate.translate
        except ImportError as exc:
            raise RuntimeError("Argos Translate is not installed on this server.") from exc

        target = _normalise_language(target_language)
        source = _normalise_language(source_language)
        if source in {"", "auto"}:
            try:
                from langdetect import detect
                source = _normalise_language(detect(text[:12000]))
            except Exception as exc:
                raise ValueError("تعذر اكتشاف لغة المستند. اختر لغة المصدر يدوياً.") from exc

        if source == target:
            return TranslationResult(text=text, provider="argos-local")

        installed = {lang.code for lang in argostranslate.translate.get_installed_languages()}
        if source not in installed or target not in installed:
            raise TranslationModelMissing(
                f"حزمة الترجمة غير مثبتة للاتجاه {source} → {target}. "
                "ثبّت حزمة اللغات من إعدادات اللغات أولاً."
            )

        # Preserve paragraph boundaries and split long text into sentence-sized chunks.
        paragraphs = re.split(r"(\n+)", text)
        output = []
        for part in paragraphs:
            if not part or part.isspace():
                output.append(part)
                continue
            sentences = re.split(r"(?<=[.!?؟。؛])(?=\s|$)", part)
            for sentence in sentences:
                remaining = sentence
                while len(remaining) > 700:
                    cut = remaining.rfind(" ", 0, 700)
                    if cut < 200:
                        cut = 700
                    output.append(argostranslate.translate.translate(remaining[:cut], source, target))
                    remaining = remaining[cut:]
                if remaining:
                    output.append(argostranslate.translate.translate(remaining, source, target))
        return TranslationResult(text="".join(output), provider="argos-local")


class DemoTranslator:
    """Explicit demo mode only; never claim this is a real translation."""
    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        return TranslationResult(
            text="[DEMO MODE] No translation provider is configured.\n\n" + text,
            provider="demo",
            is_demo=True,
        )


def get_translator():
    provider = os.getenv("TRANSLATION_PROVIDER", "argos").strip().lower()
    if provider == "demo":
        return DemoTranslator()
    if provider != "argos":
        raise RuntimeError(f"Unsupported TRANSLATION_PROVIDER: {provider}")
    return ArgosTranslator()
