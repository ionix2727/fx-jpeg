# Third-party components

FX JPEG uses PySide6/Qt (LGPLv3, dynamically linked), Pillow (HPND), MozJPEG/jpegtran (IJG, BSD-3-Clause, zlib), and libjpeg-turbo/jpegtran (IJG, BSD-3-Clause, zlib). These components remain under their respective licenses. Their copyright and license files are bundled with the application. PyInstaller uses GPL with a bootloader exception.

Qt source and license: https://www.qt.io/qt-for-python and https://code.qt.io/pyside/pyside-setup.git/
Pillow source and license: https://github.com/python-pillow/Pillow
MozJPEG 4.1.5 source and license: https://github.com/mozilla/mozjpeg/tree/v4.1.5
libjpeg-turbo source and license: https://github.com/libjpeg-turbo/libjpeg-turbo

The application does not use JPEGmini code or its patented proprietary engine and is not affiliated with JPEGmini. The visual quality mode picks the smallest re-encode that keeps PSNR at or above 40 dB against the decoded source and keeps the source chroma subsampling; the compact visual mode does the same with a 33 dB floor. Neither mode is a perceptual-quality guarantee.
