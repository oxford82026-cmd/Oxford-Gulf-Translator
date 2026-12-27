"""Preinstall the common English/Arabic Argos models into the container image."""
import argostranslate.package
import argostranslate.translate

PAIRS = (("en", "ar"), ("ar", "en"))


def has_route(source: str, target: str) -> bool:
    source_language = argostranslate.translate.get_language_from_code(source)
    target_language = argostranslate.translate.get_language_from_code(target)
    return bool(source_language and target_language and source_language.get_translation(target_language))


argostranslate.package.update_package_index()
available = argostranslate.package.get_available_packages()

for source, target in PAIRS:
    if has_route(source, target):
        print(f"Argos model already installed: {source} -> {target}")
        continue
    model = next(
        (item for item in available if item.from_code == source and item.to_code == target),
        None,
    )
    if model is None:
        raise RuntimeError(f"No Argos model is available for {source} -> {target}")
    print(f"Downloading Argos model: {source} -> {target}")
    model.install()
    if not has_route(source, target):
        raise RuntimeError(f"Argos model installation failed: {source} -> {target}")

print("Default English/Arabic Argos models are ready.")
