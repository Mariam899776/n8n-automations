# أربع أوتوميشنز جاهزة على n8n

أربع وورك فلوز شغالة، كل واحدة ملف JSON تتحمّل في n8n مباشرة، ومعاها شرح تشغيل بالعربي.
جربتهم فعليًا على n8n محلي (النسخة 2.35.7) والنتايج في فولدر `demos`.

## اللي جوه

| # | الوورك فلو | الملف | بيشتغل امتى |
|---|---|---|---|
| ١ | مساعد واتساب للمحلات والعيادات | `1-whatsapp-assistant/workflow.json` | لما عميل يبعت رسالة واتساب |
| ٢ | تذكير المواعيد أوتوماتيك | `2-appointment-reminders/workflow.json` | كل ١٥ دقيقة |
| ٣ | طلبات فيسبوك وانستجرام | `3-fb-ig-orders/workflow.json` | لما عميل يبعت رسالة على الصفحة |
| ٤ | فيديو طويل ← شورتس بكابشن | `4-long-to-shorts/workflow.json` + `shorts.py` | لما تشغّليه بنفسك |

كل فولدر فيه ملف `شرح-التشغيل.md` فيه الخطوات بالتفصيل.

## أول حاجة: تركيب n8n

n8n مجاني لو شغّالة على جهازك أو سيرفر بتاعك (خطة Community).
أسهل طريقة للتجربة على جهاز فيه Node:

```
npx n8n
```

وبعدين افتحي `http://localhost:5678` واعملي حساب، وبعدها Import من ملف الـ JSON.

**مهم لو هتبعتي الوورك فلو للعملاء:** الترخيص المجاني بيسمحلك تبني الوورك فلوز وتبيعي التركيب والاستشارة، لكن مش بيسمح إنك تأجري نسخة n8n للعميل أو تشاركيه الدخول على نسختك.
يعني كل عميل يشغّل نسخته المجانية على جهازه أو سيرفره، أو يدفع لـ n8n Cloud.
المصدر: https://docs.n8n.io/n8n-community-license/community-license/license-faq

## حاجات لازم تعمليها بنفسك (مفيش طريقة أعملها عنك)

1. **WhatsApp Cloud API**: حساب Meta Business + App + رقم مخصص للبوت + توكن دائم. الرسايل بتتحسب بالرسالة من ١ أكتوبر ٢٠٢٦ (مصر تقريبًا ٠.٠٠٣٦ دولار للرسالة الخدمية، وفيه ١٠٠٠ رسالة خدمية مجانية شهريًا لكل رقم). كارت الأسعار الرسمي: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
2. **قالب رسالة (Template) للتذكيرات**: أي رسالة بتبدأ منك مش من العميل لازم تكون قالب موافق عليه من ميتا.
3. **فيسبوك/انستجرام**: صفحة فيسبوك أو حساب انستجرام بزنس + App بصلاحيات `pages_messaging` و`instagram_manage_messages`. الصلاحيات دي محتاجة App Review من ميتا قبل ما تشتغل مع ناس غيرك: https://developers.facebook.com/docs/instagram-platform/app-review/
4. **Google Sheets**: ربط حساب جوجل من داخل n8n (Credentials ← Google Sheets OAuth2) واختيار الشيت في النود.
5. **رابط عام للويب هوك**: ميتا لازم توصل لـ n8n من الإنترنت. على السيرفر عادي، وعلى جهازك ممكن Cloudflare Tunnel مجاني.
6. **الكابشن التلقائي (اختياري)**: `pip install faster-whisper` عشان تحويل الكلام لنص يشتغل مجانًا على الجهاز.

## أمان الويب هوك (اقريها قبل ما تشغّليها)

الويب هوك في n8n افتراضيًا من غير أي مصادقة: أي حد يعرف الرابط يقدر يبعت عليه. في مساعد واتساب ده معناه إن حد غريب يقدر يبعت للبوت من غير ما يكون عميل عندك.

- **مساعد واتساب**: خلي مسار الويب هوك طويل وعشوائي (مثال `shop-assistant-7f3k9q2x`) بدل `shop-assistant`، أو من نود الويب هوك: Authentication ← Header Auth، وحطي توكن سري في الهيدر.
- **فيسبوك/انستجرام**: ميتا هي اللي بتنادي الويب هوك، فمتحطيش Header Auth عليه. سيب verify token زي ما هو، والأحسن كمان تتحققي من توقيع ميتا (`X-Hub-Signature-256`) قبل ما تنفذي الطلب.

## التكاليف بصراحة

| الحاجة | التكلفة |
|---|---|
| n8n نسخة Community | مجاني |
| Google Sheets API | مجاني |
| تحويل الكلام لنص (faster-whisper) | مجاني، بيشتغل على جهازك |
| WhatsApp: أول ١٠٠٠ رسالة خدمية شهريًا لكل رقم | مجاني |
| WhatsApp بعد كده (مصر) | ~٠.٠٠٣٦ دولار للرسالة الخدمية/الخدمية، والماركتنج أغلى بكتير (~٠.٠٦٤٤) |
| Messenger / Instagram | مجاني، بس محتاج App Review |
| سيرفر (لو عايزة تشتغل ٢٤ ساعة) | VPS رخيص ~٥ دولار شهريًا، أو جهاز عند العميل |

## اللي مش موجود (وقرارك فيه)

- **رفع الشورتس على يوتيوب أوتوماتيك**: مش معمول. لو عملناه بعدين، يوتيوب بيديك ١٠٠٠٠ وحدة يوميًا والرفع الواحد بياكل ١٦٠٠، يعني ٦ فيديوهات في اليوم. المصدر: https://developers.google.com/youtube/data/determine_quota_cost
- **الرد بالذكاء الاصطناعي الحر**: البوت الحالي بيرد بقواعد وكلمات مفتاحية، مجاني ومضمون ومش بيهلوس. لو عايزة رد أذكى، بنضيف مفتاح موديل (مدفوع بالاستخدام).
- **الدفع أونلاين**: مفيش، الطلبات بتتجمع في شيت والتحصيل يدوي.

## Tests

There are no automated tests. Each workflow was run end to end in n8n, and `demos/demo-runs.txt` has the transcript of those runs.

## How this was built

I chose the idea, wrote the requirements and decided what shipped.
An AI assistant wrote a large part of the code with me, including most of the first drafts.
I reviewed every file, ran the app and the tests, and fixed what broke.
When something did not match what I wanted, I changed it or had it redone.
The limits above are things I ran into while testing, not guesses.
