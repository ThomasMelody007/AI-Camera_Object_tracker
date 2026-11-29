"""Include native torchvision operators in their original package directory."""
from PyInstaller.utils.hooks import collect_all, get_package_paths
from pathlib import Path
datas, binaries, hiddenimports = collect_all('torchvision')
_, package_dir = get_package_paths('torchvision')
for path in Path(package_dir).glob('*.pyd'):
    binaries.append((str(path), 'torchvision'))
for path in Path(package_dir).glob('*.dll'):
    binaries.append((str(path), 'torchvision'))
