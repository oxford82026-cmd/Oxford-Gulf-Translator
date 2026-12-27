"""Make Argos Translate's optional Stanza segmenter truly optional.

The service uses Argos MiniSBD (ARGOS_CHUNK_TYPE=MINISBD), so pulling
Stanza/PyTorch into a small CPU-only host is unnecessary.
"""
from pathlib import Path
import argostranslate

sbd_path = Path(argostranslate.__file__).parent / "sbd.py"
source = sbd_path.read_text(encoding="utf-8")
source = source.replace(
    "import stanza\n",
    "try:\n    import stanza\nexcept ImportError:\n    stanza = None\n",
)
source = source.replace(
    "        if self.stanza_pipeline is None:\n            self.stanza_pipeline = stanza.Pipeline(",
    "        if self.stanza_pipeline is None:\n"
    "            if stanza is None:\n"
    "                raise RuntimeError('Stanza is not installed; use ARGOS_CHUNK_TYPE=MINISBD')\n"
    "            self.stanza_pipeline = stanza.Pipeline(",
)
if "import stanza\n" in source or "stanza = None" not in source:
    raise RuntimeError("Could not apply optional Stanza patch to Argos sbd.py")
sbd_path.write_text(source, encoding="utf-8")
print("Argos configured for MiniSBD without optional Stanza/PyTorch.")
