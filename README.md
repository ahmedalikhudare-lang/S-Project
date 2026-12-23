# S-Project
A professional psychological horror game project developed in Unreal Engine 5, focused on immersive storytelling and high-tension gameplay mechanics.


## وش في هذا الريبو

**للماب:** نزّل الريبو كملف ZIP، فك الضغط، واضغط مرتين على `BuildMap.bat`. ينسخ اللي يحتاجه للمشروع، ويفتح Unreal، ويبني الماب لحاله.
لو المشروع مو في `D:\fivenightatdarkweb 5.8\fnadw` اسحب مجلده وافلته على الملف.

لا تنسخ مجلد `Plugins` إلا إذا Visual Studio مثبت، لأن المشروع ما يفتح بدونه.

| الجزء | وش يسوي |
|---|---|
| `Tools/SenseTest/CameraCheck.exe` | يقيس كاميرتك ومايكك الحقيقيين بدون Unreal (دقيقة وحدة) |
| `Content/Python/build_redrooms_map.py` | يبني الماب كامل في مستوى جديد `/Game/RedRooms/Maps/L_Factory_Greybox` |
| `Plugins/RedRoomsSense` | الكاميرا والمايك داخل اللعبة نفسها، بدل المتصفح المخفي |

### 1. فحص الكاميرا
شغّل `Tools\SenseTest\CameraCheck.exe` من مكانه (يحتاج مجلد `Plugins` جنبه). اقفل أي برنامج ثاني يستخدم الكاميرا.
أهم رقم `fps`: المطلوب 25 أو أكثر.

### 2. الماب
`BuildMap.bat` يسوي كل شي. وبعدها، لإعادة البناء من داخل المحرر: Tools > Build RED ROOMS map (يحتاج `Python Editor Script Plugin` مفعّل، ويرفض لو فيه مستوى ما انحفظ).

السكربت ما يلمس `MainRoom`. إعادة تشغيله تمسح القطع اللي بناها هو بس، يعني أي تعديل يدوي على قطعه يضيع.
القياسات في `Content/Python/redrooms_map/layout.py`، والمصنع الكبير في `bigfactory.py`، والأغراض واللوحات في `details.py`. وبعد أي تعديل فيها: `python Tools/map_check.py <مجلد>` (يحتاج numpy وPillow وscipy).

**مسار الهروب** في `escape.py`: طريق واحد من نفق القطار لين المصعد، وعشر شترات (`RR_GATE`) مقفلة على الأبواب الجانبية. احذف أي شتر لو تبغى تفتح الباب. النقاط `RR_ESCAPE` مرتبة (`Step0`, `Step1`…) ومعها `Vent` أو `Hall` أو `Room`، عشان الوحش يلحق اللاعب عليها. فتحات التهوية ارتفاعها 125 سم، فاللاعب يحتاج Crouch.

**اللعب** (`redrooms_map/play.py` للبيانات، و`redrooms_map/game.py` للقوانين):
- كل صالة فيها مسار مسوّر واحد من باب الدخول لباب الخروج، ولكل مكان أرضيته وألوانه وإضاءته.
- 8 مهمات، كل وحدة تفتح الباب اللي بعدها: 3 مفاتيح، ذراع العجلة، تذكرتين، مفك الكاشير، 3 قواطع، البطاقة الزرقا، قلب الساعة، وذراع المصعد.
- التحديات: ليزر (نط وانحنِ)، مكابس، باركور فوق أرضية ممنوعة، وجسور بدرج وفجوة.
- في الهروب 11 سهم كذاب وراه طريق مسدود، ووحش يلحقك في كل هروب. لو مت ترجع لباب آخر مكان دخلته.
- داخل Unreal: افتح `L_Factory_Greybox` واضغط Play. المشي WASD، الجري Shift، النط Space، الانحناء C. `Content/Python/redrooms_play.py` يشغّل القوانين وقت Play داخل المحرر بس (ما يشتغل في لعبة مصدّرة؛ هذيك تحتاج Blueprint أو ++C). النصوص على الشاشة بالإنجليزي لأن خط التصحيح في Unreal ما يدعم العربي.
- فحص القوانين بدون محرك: `python Tools/game_check.py`.

**المشي في الماب من المتصفح:** `python Tools/export_walk.py <مجلد> <مجلد pyodide>` يطلع صفحة 3D من نفس القياسات، وتشغّل نفس ملف القوانين. شغّلها بـ `python -m http.server` من داخل المجلد.

كل دمية متحركة لها جذر واحد (`DOLL_Father` وأخواته) وقطعها مربوطة فيه، فحرّك الجذر بس.

الوسوم (Tags) للبرمجة: `RR_CAMERA` للكاميرات، `RR_NODE` مع اسم الدمية و`Step0..3` لأماكن الدمى، `RR_DOLL` للدمى، `RR_CHASE` لطريق مطاردة الليلة 5، و`RR_ESCAPE` لمسار الهروب، و`RR_GATE` للشترات، و`RR_DYN` مع `D:<الاسم>` للأشياء اللي تتحرك وقت اللعب، و`RR_PLAYER` للاعب.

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
