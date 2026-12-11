# AI Video Editor (Desktop)

محرر فيديو ديسكتوب مدعوم بالذكاء الاصطناعي، مبني ليعمل على أجهزة ضعيفة الآن وينمو لأجهزة أقوى لاحقاً.

> **ملاحظة:** لا يُشغَّل أي شيء على جهاز التطوير أثناء البناء. الاختبار يتم على GitHub Actions أو جهاز آخر.

## البنية

```
engine/                 محرّك Python (خدمة محلية على 127.0.0.1:8756)
  core/ffmpeg.py        FFmpeg / FFprobe + بناء فلاتر القص
  ai/engine.py          اكتشاف العتاد مع fallback (CUDA > DirectML > CPU)
  ai/backends/          cpu.py / directml.py / cuda.py
  tasks/captions.py     Whisper (faster-whisper)
  tasks/silence.py      كشف الصمت + حساب المقاطع المحفوظة
  tasks/scenes.py       كشف المشاهد (PySceneDetect)
  api.py                FastAPI
  main.py               نقطة التشغيل
app/ui/                 واجهة Tauri (HTML/CSS/JS + src-tauri)
tests/                  اختبارات خفيفة (تعمل بدون FFmpeg أو نماذج)
.github/workflows/ci.yml
```

## التشغيل (لاحقاً، على جهاز مؤهل)

المحرّك:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m engine.main
```

الواجهة:
```powershell
cd app/ui
npm install
npm run tauri dev
```

## سطر الأوامر (بدون واجهة)

```powershell
python -m engine info clip.mp4
python -m engine silence clip.mp4
python -m engine scenes clip.mp4
python -m engine captions clip.mp4 --srt out.srt
python -m engine proxy clip.mp4
```

`python -m engine` يشغّل الـCLI، بينما `python -m engine.main` يشغّل خدمة الـAPI.

## التغليف (بناء المثبّت على GitHub)

البناء الثقيل (Rust + Tauri) لا يُشغّل على جهاز التطوير. `.github/workflows/release.yml` يبنيه على GitHub عند دفع وسم (tag):

```powershell
git tag v0.1.0
git push origin v0.1.0
```

ثم نزّل المثبّت من Actions ← Artifacts. الأيقونة تُولّد في الـCI عبر `scripts/make_icon.py`، والواجهة تُجمّع في `dist/` قبل البناء.

**المحرّك مضمَّن كـsidecar:** يبني الـCI ملف `engine.exe` واحداً بـPyInstaller من `sidecar.py`، وتضعه Tauri داخل الحزمة (`externalBin`) وتشغّله مع الواجهة. **FFmpeg وFFprobe وonnxruntime مضمَّنة**؛ أوزان نماذج Whisper نفسها غير مضمّنة بعد.

## الاختبار على GitHub

عند رفع المشروع إلى GitHub، ملف `.github/workflows/ci.yml` يشغّل الاختبارات تلقائياً على سيرفرات GitHub (وليس جهازك):

```powershell
git init
git add .
git commit -m "initial scaffold"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

الاختبارات في `tests/` خفيفة عمداً: لا تحتاج FFmpeg ولا Whisper ولا onnxruntime.

## المواصفات المستهدفة للمنتج

| المستوى | العتاد |
|---|---|
| حد أدنى | 8 GB RAM، CPU رباعي، GPU متكامل |
| موصى به | 16 GB RAM، 6–8 أنوية، 6–8 GB VRAM |
| مريح | 32 GB RAM، 12 GB VRAM |
| احترافي | 64 GB RAM، 16 GB+ VRAM |

## خارطة الطريق

- [x] هيكل المحرّك + تجريد الـAI + الاختبارات + CI
- [x] API: proxy للتحرير الخفيف + تصدير SRT + اختبارات الـAPI
- [x] واجهة سطر أوامر (CLI) + اختبارات المهام عبر محاكاة FFmpeg
- [x] ربط واجهة Tauri بالمحرّك (proxy / SRT / قص الصمت)
- [x] إزالة الخلفية والـmatting خلف `AIEngine` (بنموذج ONNX يوفّره المستخدم)
- [x] حفظ المشاريع والتحريرات (SQLite)
- [ ] تحسين الجودة والتتبّع الكامل (يُختبر على GPU سحابي)
