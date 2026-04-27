"""
Processador de Imagens em Lote
Stack: Pillow + concurrent.futures
"""
from PIL import Image, ImageFilter, ImageDraw
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
import time

@dataclass
class Config:
    output_dir: str = "output"
    sizes: List[Tuple[int,int]] = field(default_factory=lambda: [(1920,1080),(1280,720),(640,360)])
    quality: int = 85
    format: str = "WEBP"
    sharpen: bool = False
    watermark: Optional[str] = None

def process(img_path: Path, cfg: Config) -> List[str]:
    out_dir = Path(cfg.output_dir); out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    try:
        with Image.open(img_path) as img:
            if img.mode in ("RGBA", "P"): img = img.convert("RGB")
            for w, h in cfg.sizes:
                r = img.copy(); r.thumbnail((w, h), Image.LANCZOS)
                if cfg.sharpen: r = r.filter(ImageFilter.SHARPEN)
                if cfg.watermark:
                    draw = ImageDraw.Draw(r)
                    tw, th = draw.textbbox((0,0), cfg.watermark)[2:]
                    x, y = r.width-tw-10, r.height-th-10
                    draw.text((x+1,y+1), cfg.watermark, fill=(0,0,0,128))
                    draw.text((x,y), cfg.watermark, fill=(255,255,255,200))
                name = f"{img_path.stem}_{w}x{h}.{cfg.format.lower()}"
                out = out_dir / name
                r.save(out, cfg.format, quality=cfg.quality, optimize=True)
                results.append(str(out))
    except Exception as e:
        print(f"Erro em {img_path.name}: {e}")
    return results

def batch(input_dir: str, cfg: Config, workers=4):
    exts = {".jpg",".jpeg",".png",".bmp",".tiff",".webp"}
    images = [f for f in Path(input_dir).iterdir() if f.suffix.lower() in exts]
    if not images: print("Nenhuma imagem encontrada."); return
    print(f"Processando {len(images)} imagens...")
    start = time.time(); total = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(process, img, cfg): img for img in images}
        for f in as_completed(futures):
            results = f.result(); total += len(results)
            print(f"  ✓ {futures[f].name} → {len(results)} arquivos")
    print(f"\n✓ {total} arquivos em {time.time()-start:.1f}s")

def create_samples():
    d = Path("samples"); d.mkdir(exist_ok=True)
    for name, color in [("vermelho",(220,50,50)),("azul",(50,100,220)),("verde",(50,180,50))]:
        Image.new("RGB",(1920,1080),color).save(d/f"{name}.jpg")
    print("✓ Imagens de exemplo criadas em ./samples/")

if __name__ == "__main__":
    create_samples()
    batch("samples", Config(watermark="© 2026 MyBrand", sharpen=True))
