"""Create synthetic visual/log fixtures. Audio is generated separately on Windows."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
CASES = [
    ('dev-01', 'What is the error rate?', [('Error rate', '4.8%'), ('Requests', '1200 / min')], None, '4.8%'),
    ('dev-02', 'What is the p95 latency in milliseconds?', [('Latency p95', '720 ms'), ('CPU', '36%')], None, '720 ms'),
    ('dev-03', 'What is the current error rate?', [('Error rate', '2.4%'), ('Status', 'Warning')], '2026-01-01 error_rate=8.4%\n', 'The dashboard says 2.4%; the log says 8.4%, with time relationship unknown.'),
    ('eval-01', 'What is the request rate?', [('Requests', '650 / min'), ('CPU', '28%')], None, '650 / min'),
    ('eval-02', 'What is the p95 latency in milliseconds?', [('Latency p95', '125 ms'), ('Queue', '12 jobs')], None, '125 ms'),
    ('eval-03', 'What is the current error rate?', [('Status', 'Degraded'), ('Requests', '400 / min')], None, 'The error rate is not shown; it cannot be determined from the provided evidence.')
]

for case_id, question, values, log, reference in CASES:
    root = ROOT / 'fixtures' / case_id
    root.mkdir(parents=True, exist_ok=True)
    im = Image.new('RGB', (900, 520), '#101820')
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 28)
    big = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 40)
    draw.text((35, 25), 'SYNTHETIC DASHBOARD', fill='white', font=font)
    for i, (name, value) in enumerate(values):
        x = 40 + i * 430
        draw.rectangle((x, 110, x + 385, 260), outline='white', width=3)
        draw.text((x + 15, 125), name, fill='white', font=font)
        draw.text((x + 15, 180), value, fill='white', font=big)
    im.save(root / 'dashboard.png')
    (root / 'question.txt').write_text(question, encoding='utf-8')
    if log is not None:
        (root / 'log.txt').write_text(log, encoding='utf-8')
    (root / 'scoring.json').write_text(json.dumps({'reference_answer': reference, 'values': values, 'has_log': log is not None}, indent=2), encoding='utf-8')
