"""End-to-end smoke test for both free English/Arabic Argos directions."""
import argostranslate.package
import argostranslate.translate

argostranslate.package.update_package_index()
available = argostranslate.package.get_available_packages()

for source, target, sample in (
    ("en", "ar", "Hello, how are you?"),
    ("ar", "en", "مرحبا، كيف حالك؟"),
):
    source_language = argostranslate.translate.get_language_from_code(source)
    target_language = argostranslate.translate.get_language_from_code(target)
    route = source_language.get_translation(target_language) if source_language and target_language else None
    if route is None:
        model = next((item for item in available if item.from_code == source and item.to_code == target), None)
        if model is None:
            raise RuntimeError(f"No Argos package available for {source} -> {target}")
        model.install()

    translated = argostranslate.translate.translate(sample, source, target)
    if not translated or translated.strip() == sample:
        raise RuntimeError(f"Argos did not translate {source} -> {target}: {translated!r}")
    print(f"Argos translation passed ({source} -> {target}): {translated}")
