from dataclasses import dataclass

@dataclass
class TranslationResult:
    text: str
    provider: str
    is_demo: bool

class DemoTranslator:
    """Safe placeholder: never presents fabricated output as a real translation."""
    def translate(self, text: str, source_language: str, target_language: str) -> TranslationResult:
        return TranslationResult(
            text="[DEMO MODE] No translation provider is configured. "
                 "Connect an approved translation provider before using this result.\n\n" + text,
            provider="demo",
            is_demo=True,
        )

def get_translator():
    # Provider adapters can be added here without changing the API routes.
    return DemoTranslator()
