"""Fetch and verify the two quantized MiniLM models."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess

root = Path(__file__).parent
models = root / 'models'
models.mkdir(exist_ok=True)


def fetch(line):
    digest, name = line.split()
    path = models / name
    model = 'all-MiniLM-L6-v2' if name.startswith('dense') else 'ms-marco-MiniLM-L-6-v2'
    asset = 'tokenizer.json' if name.endswith('json') else 'onnx/model_quantized.onnx'
    if not path.exists():
        subprocess.run(['curl', '-fsSL', '--retry', '3',
                        f'https://huggingface.co/Xenova/{model}/resolve/main/{asset}',
                        '-o', str(path)], check=True)
    if sha256(path.read_bytes()).hexdigest() != digest:
        path.unlink()
        raise ValueError(f'Unexpected checksum for {name}')


with ThreadPoolExecutor(4) as pool:
    list(pool.map(fetch, (root / 'checksums').read_text().splitlines()))
