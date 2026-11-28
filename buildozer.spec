[app]
title = Accords de guitare
package.name = accordsguitare
package.domain = org.accords
source.dir = .
source.include_exts = py,png,PNG,ogg,ttf,json
source.exclude_dirs = .github,bin,.buildozer
version = 5.3
requirements = python3,pygame,android
icon.filename = %(source.dir)s/icon.png
orientation = portrait
fullscreen = 1

# Aucune permission : les réglages sont stockés dans le dossier privé de l'appli
android.permissions =
android.api = 33
android.ndk = 25b
p4a.branch = v2023.09.16
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
