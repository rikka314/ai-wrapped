"""Build the public share-card engine. Install qrcode for regeneration only."""
from pathlib import Path
import json,qrcode
root=Path(__file__).resolve().parent.parent
code=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q,border=4)
code.add_data('https://rikka314.github.io/ai-wrapped/ai/')
code.make(fit=True)
qr=[''.join('1' if bit else '0' for bit in r) for r in code.get_matrix()]
src=(root/'web/share.source.js').read_text(encoding='utf-8')
(root/'docs/share.js').write_text(src.replace('__QR_MATRIX__',json.dumps(qr)),encoding='utf-8')
