[app]
title = NOOR AI
package.name = noorai
package.domain = com.noorai
source.dir = .
source.include_exts = py,png,jpg,kv,json,txt,md
version = 0.2.0
requirements = python3==3.11.6,hostpython3==3.11.6,kivy,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO
android.api = 33
android.minapi = 24
android.archs = armeabi-v7a
android.accept_sdk_license = True
android.extra_manifest_xml = ./queries.xml

[buildozer]
log_level = 2
warn_on_root = 1
