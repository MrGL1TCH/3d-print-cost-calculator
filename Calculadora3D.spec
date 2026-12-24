# -*- mode: python ; coding: utf-8 -*-
# Genera un solo .exe:  pyinstaller Calculadora3D.spec
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ["main.py"],
    datas=collect_data_files("customtkinter"),
    hiddenimports=["data.exportadores.pdf", "data.exportadores.png", "data.exportadores.hoja"],
    excludes=["pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="Calculadora3D", console=False, upx=False)
