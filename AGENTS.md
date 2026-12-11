# AGENTS.md

مشروع: محرر فيديو ديسكتوب مدعوم بالـAI (Tauri + محرّك Python محلي).

## القواعد الإلزامية

- **لا تشغّل أي أمر أو بناء أو اختبار على جهاز المستخدم.** الجهاز ضعيف وفيه مشاكل.
  اكتب الملفات فقط. التحقق يتم عبر GitHub Actions أو جهاز آخر.
- تواصل مع المستخدم بالعربية؛ الكود والمسمّيات بالإنجليزية.
- **كل استيراد ثقيل يكون lazy** (داخل الدالة): `faster_whisper`، `scenedetect`، `onnxruntime`.
  هذا يبقي الاختبارات تعمل بدون نماذج أو FFmpeg.
- لا تثبّت CUDA/CPU مباشرة. مرّ دائماً عبر `engine.ai.engine.AIEngine`.
- حافظ على بنية المشروع ونمطه الموجود.

## البنية

```
engine/core/     FFmpeg + proxy
engine/ai/       تجريد العتاد (CPU / DirectML / CUDA)
engine/tasks/    captions, silence, scenes
engine/api.py    FastAPI محلي
app/ui/          واجهة Tauri
tests/           اختبارات خفيفة
```

## الأوامر (على CI أو جهاز آخر فقط)

```powershell
pip install -r requirements.txt
python -m engine.main          # API على 127.0.0.1:8756
pytest                         # اختبارات
cd app/ui; npm install; npm run tauri dev
```
