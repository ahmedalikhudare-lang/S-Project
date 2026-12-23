# S-Project
A professional psychological horror game project developed in Unreal Engine 5, focused on immersive storytelling and high-tension gameplay mechanics.


## وش في هذا الريبو

الملفات مرتبة مثل مجلد مشروع Unreal: انسخ `Plugins` و`Content` و`Tools` داخل `D:\fivenightatdarkweb 5.8\fnadw`.

| الجزء | وش يسوي |
|---|---|
| `Tools/SenseTest/CameraCheck.exe` | يقيس كاميرتك ومايكك الحقيقيين بدون Unreal (دقيقة وحدة) |
| `Content/Python/build_redrooms_map.py` | يبني الماب كامل في مستوى جديد `/Game/RedRooms/Maps/L_Factory_Greybox` |
| `Plugins/RedRoomsSense` | الكاميرا والمايك داخل اللعبة نفسها، بدل المتصفح المخفي |

### 1. فحص الكاميرا
شغّل `Tools\SenseTest\CameraCheck.exe` من مكانه (يحتاج مجلد `Plugins` جنبه). اقفل أي برنامج ثاني يستخدم الكاميرا.
أهم رقم `fps`: المطلوب 25 أو أكثر.

### 2. الماب
1. احفظ شغلك بـ Ctrl+S (السكربت يرفض يشتغل لو فيه مستوى ما انحفظ).
2. فعّل `Python Editor Script Plugin` من Edit > Plugins.
3. Tools > Execute Python Script > `Content/Python/build_redrooms_map.py`.

السكربت ما يلمس `MainRoom`. إعادة تشغيله تمسح القطع اللي بناها هو بس، يعني أي تعديل يدوي على قطعه يضيع.
القياسات كلها في `Content/Python/redrooms_map/layout.py`. وبعد أي تعديل فيها: `python Tools/map_check.py <مجلد>` (يحتاج numpy وPillow).

الوسوم (Tags) للبرمجة: `RR_CAMERA` للكاميرات، `RR_NODE` مع اسم الدمية و`Step0..3` لأماكن الدمى، `RR_DOLL` للدمى، `RR_CHASE` لطريق المطاردة.

### 3. الحساس
يحتاج Visual Studio 2022 مع "Game development with C++". افتح المشروع ووافق على بناء الإضافة.
في البلوبرنت: `Get RedRoomsSenseSubsystem`، ثم:
- `StartSense` بعد موافقة اللاعب، و`GetCameraTexture` لشاشة CAM 00.
- `BeginRule` لما تبدأ علامة الدمية (مع مهلة بالثواني)، والحدث `OnRuleBroken` لو كسر القاعدة، و`EndRule` لما تروح.
- `OnBlink` لكل رمشة. وللأوامر: `ResetCounters` وبعدها راقب `Phrases` (العدّ والبكاء) أو `Jumps` (القفز).
- لو `GetRuleState` رجّع `NoDevice` فالكاميرا وقفت: ارجع للأزرار، ولا تقتل اللاعب.

الصور والصوت ما تنحفظ ولا تطلع من الجهاز.

### مكونات خارجية
ONNX Runtime (MIT، الرخصة جنب الملف)، ونماذج الوجه من Google MediaPipe Face Landmarker (Apache 2.0، محوّلة إلى ONNX).
