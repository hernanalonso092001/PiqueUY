[app]

title = PiqueUY Pesca Uruguay
package.name = piqueuy
package.domain = com.uy
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db,json,ttf
source.exclude_dirs = .venv,.github,bin,.buildozer,__pycache__
version = 1.0.0

# Fijamos Python 3.11.5, Kivy 2.3.0 y MapView (OSM/Satelite con cache offline)
requirements = hostpython3==3.11.5,python3==3.11.5,kivy==2.3.0,kivy-garden.mapview,requests,urllib3,charset-normalizer,idna,sqlite3,openssl,certifi

orientation = portrait
fullscreen = 0
icon.filename = assets/icon.png
presplash.color = #0B151B

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,CAMERA,READ_MEDIA_IMAGES,READ_EXTERNAL_STORAGE

# Configuración blindada para GitHub Actions + Google Play Store (API 34)
android.api = 34
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

# Rama estable probada de python-for-android (evita Python 3.14)
p4a.branch = release-2024.01.21

[buildozer]
log_level = 1
warn_on_root = 0
