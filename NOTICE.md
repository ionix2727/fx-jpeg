# Third-party components

FX JPEG uses PySide6/Qt (LGPLv3, dynamically linked), Pillow (HPND), MozJPEG/jpegtran (IJG, BSD-3-Clause, zlib), libjpeg-turbo, through Pillow (IJG, BSD-3-Clause, zlib), jpegli (cjpegli and ssimulacra2, BSD-3-Clause) with Highway (Apache-2.0 or BSD-3-Clause) and Little CMS (MIT). These components remain under their respective licenses. Their copyright and license files are bundled with the application. PyInstaller uses GPL with a bootloader exception.

Qt source and license: https://www.qt.io/qt-for-python and https://code.qt.io/pyside/pyside-setup.git/
Pillow source and license: https://github.com/python-pillow/Pillow
MozJPEG 4.1.5 source and license: https://github.com/mozilla/mozjpeg/tree/v4.1.5
libjpeg-turbo source and license: https://github.com/libjpeg-turbo/libjpeg-turbo
jpegli source and license (commit c7d342c25d3587ac0110c915989ad94f414b6c8d): https://github.com/google/jpegli
Highway: https://github.com/google/highway · Little CMS: https://github.com/mm2/Little-CMS

The application does not use any patented proprietary JPEG encoding engines. The lossy levels encode with jpegli; the imperceptible level keeps the smallest result scoring at least 85 on SSIMULACRA2. A metric score is not a guarantee of what a person will see.
