import os
import sys
from pathlib import Path

import whisper

if len(sys.argv) < 2:
    print('')
    raise SystemExit(1)

AUDIO_PATH = sys.argv[1]
CACHE_DIR = Path.home() / '.cache' / 'whisper'
MODEL_CANDIDATES = [
    os.getenv('WHISPER_MODEL'),
    'large-v3-turbo',
    'base',
    'tiny',
]
PROMPT = (
    'Фитнес-тренер диктует данные клиента на русском языке: имя и фамилия, возраст, рост, вес, '
    'упражнение, жим, присед, тяга, выпады, плечи, бицепс, трицепс, спина, подход, повтор, '
    'килограмм, талия, жир, дата тренировки.'
)


def pick_model_name():
    checked = []
    for name in MODEL_CANDIDATES:
        if not name or name in checked:
            continue
        checked.append(name)
        if (CACHE_DIR / f'{name}.pt').exists():
            return name
    return 'tiny'


model_name = pick_model_name()
model = whisper.load_model(model_name)
result = model.transcribe(
    AUDIO_PATH,
    language='ru',
    task='transcribe',
    fp16=False,
    temperature=0,
    beam_size=5,
    best_of=5,
    condition_on_previous_text=False,
    initial_prompt=PROMPT,
)
text = ' '.join((result.get('text') or '').split())
print(text.strip())
