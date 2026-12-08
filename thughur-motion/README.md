# موشن جرافيك «منصة النشاط الرياضي — دوري حماة الثغور» — 1080×1920 @ 60fps (60 ثانية)

- `index.html` — الأنيميشن (افتحه في المتصفح، اضغط للإيقاف، `?t=12.5` لعرض لحظة محددة).
- `audio.py` — الموسيقى والمؤثرات الصوتية متزامنة مع المشاهد.
- `render.mjs` — تصدير الفيديو.

```bash
python3 audio.py out/sfx.wav
node render.mjs --fps 60 --audio out/sfx.wav --out out/hamat-althughur.mp4
```
