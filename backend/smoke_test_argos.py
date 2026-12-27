"""End-to-end smoke test for the free English-to-Arabic Argos model."""
import argostranslate.package
import argostranslate.translate

argostranslate.package.update_package_index()
packages = argostranslate.package.get_available_packages()
model = next((item for item in packages if item.from_code == "en" and item.to_code == "ar"), None)
if model is None:
    raise RuntimeError("No English-to-Arabic Argos package is available in the index.")

download_path = model.download()
argostranslate.package.install_from_path(download_path)
translated = argostranslate.translate.translate("Hello, how are you?", "en", "ar")
if not translated or translated.strip() == "Hello, how are you?":
    raise RuntimeError(f"Argos did not translate the smoke-test phrase: {translated!r}")
print(f"English-to-Arabic Argos translation passed: {translated}")
