from pathlib import Path
script_dir=Path(__file__).parent
for file in ['build.py','bow.py','decor.py','motion.py','studio.py','delivery.py']:
    if (script_dir/file).is_file():exec(compile((script_dir/file).read_text(encoding='utf-8-sig'),file,'exec'))
