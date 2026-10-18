import os
import io
import base64
import time
import asyncio
import httpx
import re
import wave
from typing import Dict, Any, Optional

from services.config import config

class TTSEngine:
    """Multi-Provider Neural Text-to-Speech Engine."""

    _failed_voice_ids = set()
    _gemini_live_disabled = False
    _elevenlabs_disabled = True  # ElevenLabs disabled — Gemini only

    # TTS Throttling
    _last_tts_time: float = 0
    _tts_min_interval: float = 1.0  # Minimum seconds between TTS calls

    @classmethod
    def _check_throttle(cls) -> bool:
        """Check if TTS call is allowed (rate limited)."""
        import time
        now = time.time()
        if now - cls._last_tts_time < cls._tts_min_interval:
            return False
        cls._last_tts_time = now
        return True

    @classmethod
    def _ensure_env_loaded(cls):
        """Ensures .env variables are loaded into os.environ if not already present."""
        if not os.environ.get("GEMINI_API_KEY"):
            try:
                from pathlib import Path
                env_path = Path(__file__).resolve().parent.parent / '.env'
                if env_path.exists():
                    with open(env_path, 'r', encoding='utf-8') as f:
                        for line in f:
                            line = line.strip()
                            if '=' in line and not line.startswith('#'):
                                k, v = line.split('=', 1)
                                k, v = k.strip(), v.strip()
                                if k and k not in os.environ:
                                    os.environ[k] = v
            except Exception:
                pass
    VOICE_PRESETS = {
        "stonic": {
            "edge": "en-US-JennyNeural",  # Crisp, intelligent, natural female AI
            "elevenlabs_id": config.voice.VOICE_IDS["default"],  # Primary Stonic Voice ID
            "elevenlabs_pool": [
                config.voice.VOICE_IDS["default"],
                config.voice.VOICE_IDS["alt"],
                config.voice.VOICE_IDS["v3"],
                config.voice.VOICE_IDS["eleven_default"],
                config.voice.VOICE_IDS["eleven_bella"],
                config.voice.VOICE_IDS["eleven_ella"]
            ],
            "openai_voice": "nova",  # Warm, bright female
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "stonic_alt": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": config.voice.VOICE_IDS["alt"],  # Voice 2
            "elevenlabs_pool": [
                config.voice.VOICE_IDS["alt"],
                config.voice.VOICE_IDS["v3"],
                config.voice.VOICE_IDS["default"],
                config.voice.VOICE_IDS["eleven_default"],
                config.voice.VOICE_IDS["eleven_bella"],
                config.voice.VOICE_IDS["eleven_ella"]
            ],
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "stonic_v3": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": config.voice.VOICE_IDS["v3"],  # Katie (Soft Whispering ASMR)
            "elevenlabs_pool": [
                config.voice.VOICE_IDS["v3"],
                config.voice.VOICE_IDS["default"],
                config.voice.VOICE_IDS["alt"],
            ],
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.12,
            "rate": 1.05,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)", "Samantha", "Victoria", "en-US"]
        },
        "jarvis": {
            "edge": "en-US-ChristopherNeural",
            "elevenlabs_id": config.voice.AGENT_VOICES["jarvis"], # Callum (grounded male voice)
            "openai_voice": "onyx",
            "browser_lang": "en-US",
            "pitch": 0.92,
            "rate": 1.05,
            "preferred_voices": ["Google UK English Male", "Microsoft Christopher Online (Natural)"]
        },
        "alice": {
            "edge": "en-GB-SoniaNeural",
            "elevenlabs_id": config.voice.AGENT_VOICES["alice"], # Alice (executive, clear, confident female)
            "openai_voice": "nova",
            "browser_lang": "en-GB",
            "pitch": 1.04,
            "rate": 1.02,
            "preferred_voices": ["Google UK English Female", "Microsoft Sonia Online (Natural)", "en-GB"]
        },
        "bob": {
            "edge": "en-US-GuyNeural",
            "elevenlabs_id": config.voice.AGENT_VOICES["bob"], # Callum (sharp, tech engineer)
            "openai_voice": "onyx",
            "browser_lang": "en-US",
            "pitch": 0.94,
            "rate": 1.10,
            "preferred_voices": ["Google US English Male", "Microsoft Guy Online (Natural)", "en-US"]
        },
        "carol": {
            "edge": "en-US-AriaNeural",
            "elevenlabs_id": config.voice.AGENT_VOICES["carol"], # Laura (energetic, bright female mobile specialist)
            "openai_voice": "shimmer",
            "browser_lang": "en-US",
            "pitch": 1.16,
            "rate": 1.06,
            "preferred_voices": ["Google US English Female", "Microsoft Aria Online (Natural)", "en-US"]
        },
        "dave": {
            "edge": "en-US-EricNeural",
            "elevenlabs_id": config.voice.AGENT_VOICES["dave"], # Callum (tactical military intelligence)
            "openai_voice": "echo",
            "browser_lang": "en-US",
            "pitch": 0.82,
            "rate": 0.94,
            "preferred_voices": ["Google UK English Male", "Microsoft Eric Online (Natural)", "en-GB"]
        },
        "urdu": {
            "edge": os.environ.get("STONIC_URDU_EDGE_VOICE", "hi-IN-SwaraNeural"), # Soft, sweet, emotional companion voice (Swara) or formal Pakistani (ur-PK-UzmaNeural)
            "elevenlabs_id": os.environ.get("STONIC_URDU_VOICE_ID", "WUgmmuDCpFXQ4z0NUUYX"), # Aisha (Sweet Expressive Companion)
            "elevenlabs_pool": [
                os.environ.get("STONIC_URDU_VOICE_ID", "WUgmmuDCpFXQ4z0NUUYX"), # Aisha (Urdu/Hindi)
                config.voice.VOICE_IDS["default"],
                config.voice.VOICE_IDS["alt"],
                config.voice.VOICE_IDS["v3"],
                config.voice.VOICE_IDS["eleven_default"],
                config.voice.VOICE_IDS["eleven_bella"]
            ],
            "openai_voice": "nova",
            "browser_lang": "ur-PK",
            "pitch": 1.05,
            "rate": 1.02,
            "preferred_voices": ["Microsoft Swara Online (Natural)", "Microsoft Uzma Online (Natural)", "Google اردو", "Urdu"]
        },
        "female": {
            "edge": "en-US-JennyNeural",
            "elevenlabs_id": config.voice.VOICE_IDS["eleven_default"], # Rachel
            "openai_voice": "nova",
            "browser_lang": "en-US",
            "pitch": 1.05,
            "rate": 1.0,
            "preferred_voices": ["Google US English Female", "Microsoft Jenny Online (Natural)"]
        }
    }

    EMOTION_PROSODY = {
        "calm": {"edge_rate": "+0%", "edge_pitch": "+0Hz", "pitch": 1.12, "rate": 1.00},
        "happy": {"edge_rate": "+6%", "edge_pitch": "+10Hz", "pitch": 1.20, "rate": 1.06},
        "empathetic": {"edge_rate": "-5%", "edge_pitch": "-5Hz", "pitch": 1.08, "rate": 0.95},
        "curious": {"edge_rate": "+2%", "edge_pitch": "+6Hz", "pitch": 1.16, "rate": 1.02},
        "urgent": {"edge_rate": "+15%", "edge_pitch": "+14Hz", "pitch": 1.22, "rate": 1.14},
        "playful": {"edge_rate": "+5%", "edge_pitch": "+8Hz", "pitch": 1.18, "rate": 1.05}
    }

    ROMAN_URDU_MARKERS = {
        'aap', 'ap', 'main', 'mein', 'hum', 'ham', 'humein', 'hamein', 'kya', 'kiya',
        'kaise', 'kaisa', 'kaisi', 'kese', 'hoon', 'hun', 'hai', 'hain', 'ho', 'theek',
        'thik', 'thaak', 'bohat', 'bht', 'acha', 'achha', 'achhi', 'achi', 'shukriya',
        'salam', 'assalam', 'walaikum', 'ji', 'jee', 'karein', 'karo', 'raha', 'rahi',
        'rahe', 'bilkul', 'fikar', 'fikr', 'dost', 'bhai', 'sunao', 'sunayein', 'yeh',
        'ye', 'woh', 'wo', 'ko', 'se', 'par', 'pe', 'bhi', 'nahi', 'ni', 'na', 'aur',
        'or', 'kuch', 'kxh', 'ab', 'abhi', 'kare', 'karen', 'krna', 'kr', 'kar', 'karta',
        'karti', 'karte', 'karke', 'krke', 'wala', 'wali', 'wale', 'hoga', 'hogi', 'honge',
        'chahiye', 'bol', 'bolti', 'bolte', 'baat', 'bat', 'khayal', 'rakhein', 'kren',
        'apka', 'apki', 'apke', 'mera', 'meri', 'mere', 'tum', 'tumhara', 'tumhari',
        'tumhare', 'phir', 'aaj', 'kal', 'din', 'raat', 'subah', 'sham', 'waqt', 'khush',
        'khushi', 'pyara', 'pyari', 'aawaz', 'awaz', 'batao', 'batayein', 'madad',
        'hamesha', 'hazir', 'kahiye', 'lagta', 'lagti', 'lagte', 'laga', 'sath', 'maza',
        'maze', 'yaad', 'aata', 'aati', 'aate', 'aaya', 'chal', 'chalo', 'chalein', 'tension'
    }

    ROMAN_TO_URDU_MAP = {
        # Greetings & Salutations
        'salam': 'سلام', 'assalam': 'السلام', 'assalamu': 'السلام', 'alaikum': 'علیکم', 'o': 'و',
        'walaikum': 'وعلیکم', 'walekum': 'وعلیکم', 'aoa': 'السلام علیکم', 'adaab': 'آداب',
        'shukriya': 'شکریہ', 'dhanwad': 'شکریہ', 'welcome': 'خوش آمدید', 'khushamdeed': 'خوش آمدید',

        # Names & Identifiers
        'abdullah': 'عبداللہ', 'asim': 'عاصم', 'bin': 'بن', 'stonic': 'سٹونک', 'jarvis': 'جاروس',
        'alice': 'ایلس', 'bob': 'باب', 'carol': 'کیرول', 'dave': 'ڈیو',

        # Pronouns & Quantifiers
        'main': 'میں', 'mein': 'میں', 'hum': 'ہم', 'ham': 'ہم', 'humein': 'ہمیں', 'hamein': 'ہمیں',
        'aap': 'آپ', 'ap': 'آپ', 'aapka': 'آپ کا', 'apka': 'آپ کا', 'aapki': 'آپ کی', 'apki': 'آپ کی',
        'aapke': 'آپ کے', 'apke': 'آپ کے', 'tum': 'تم', 'tumhara': 'تمہارا', 'tumhari': 'تمہاری',
        'tumhare': 'تمہارے', 'mera': 'میرا', 'meri': 'میری', 'mere': 'میرے', 'yeh': 'یہ', 'ye': 'یہ',
        'woh': 'وہ', 'wo': 'وہ', 'is': 'اس', 'iska': 'اس کا', 'iski': 'اس کی', 'iske': 'اس کے',
        'us': 'اس', 'uska': 'اس کا', 'uski': 'اس کی', 'uske': 'اس کے', 'in': 'ان', 'inka': 'ان کا',
        'inki': 'ان کی', 'inke': 'ان کے', 'un': 'ان', 'unka': 'ان کا', 'unki': 'ان کی', 'unke': 'ان کے',
        'apna': 'اپنا', 'apni': 'اپنی', 'apne': 'اپنے', 'koi': 'کوئی', 'kisi': 'کسی', 'kuch': 'کچھ',
        'kxh': 'کچھ', 'sab': 'سب', 'sabhi': 'سبھی',

        # Helping Verbs & State
        'hai': 'ہے', 'hain': 'ہیں', 'ho': 'ہو', 'hoon': 'ہوں', 'hun': 'ہوں', 'tha': 'تھا',
        'thi': 'تھی', 'the': 'تھے', 'hoga': 'ہوگا', 'hogi': 'ہوگی', 'honge': 'ہوں گے',
        'hote': 'ہوتے', 'hoti': 'ہوتی', 'hota': 'ہوتا', 'hua': 'ہوا', 'hui': 'ہوئی', 'hue': 'ہوئے',
        'raha': 'رہا', 'rahi': 'رہی', 'rahe': 'رہے', 'chahiye': 'چاہیے', 'theek': 'ٹھیک',
        'thik': 'ٹھیک', 'thaak': 'ٹھاک',

        # Common Verbs
        'kare': 'کرے', 'karein': 'کریں', 'karen': 'کریں', 'karo': 'کرو', 'karna': 'کرنا',
        'krna': 'کرنا', 'karni': 'کرنی', 'krni': 'کرنی', 'karne': 'کرنے', 'krne': 'کرنے',
        'karta': 'کرتا', 'karti': 'کرتی', 'karte': 'کرتے', 'krta': 'کرتا', 'krti': 'کرتی',
        'krte': 'کرتے', 'kar': 'کر', 'kr': 'کر', 'karke': 'کر کے', 'krke': 'کر کے', 'kiya': 'کیا',
        'bol': 'بول', 'bolti': 'بولتی', 'bolte': 'بولتے', 'bolta': 'بولتا', 'bola': 'بولا',
        'boli': 'بولی', 'bole': 'بولے', 'batao': 'بتاؤ', 'batayein': 'بتائیں', 'batana': 'بتانا',
        'bataya': 'بتایا', 'batayi': 'بتائی', 'bataye': 'بتائے', 'kaho': 'کہو', 'kahiye': 'کہیے',
        'kehna': 'کہنا', 'kehta': 'کہتا', 'kehti': 'کہتی', 'kehte': 'کہتے', 'kaha': 'کہا',
        'sun': 'سن', 'sunao': 'سناؤ', 'sunayein': 'سنائیں', 'sunna': 'سننا', 'sunte': 'سنتے',
        'sunti': 'سنتی', 'sunta': 'سنتا', 'suna': 'سنا', 'dekh': 'دیکھ', 'dekho': 'دیکھو',
        'dekhein': 'دیکھیں', 'dekhna': 'دیکھنا', 'dekhta': 'دیکھتا', 'dekhti': 'دیکھتی',
        'dekhte': 'دیکھتے', 'dekha': 'دیکھا', 'samajh': 'سمجھ', 'samjho': 'سمجھو', 'samjhein': 'سمجھیں',
        'samajhna': 'سمجھنا', 'samjha': 'سمجھا', 'samjhi': 'سمجھی', 'samjhe': 'سمجھے',
        'ja': 'جا', 'jao': 'جاؤ', 'jaayein': 'جائیں', 'jana': 'جانا', 'jata': 'جاتا',
        'jati': 'جاتی', 'jate': 'جاتے', 'gaya': 'گیا', 'gayi': 'گئی', 'gaye': 'گئے',
        'aa': 'آ', 'aao': 'آؤ', 'aayein': 'آئیں', 'aana': 'آنا', 'aata': 'آتا', 'aati': 'آتی',
        'aate': 'آتے', 'aaya': 'آیا', 'aayi': 'آئی', 'aaye': 'آئے', 'chal': 'چل', 'chalo': 'چلو',
        'chalein': 'چلیں', 'chalna': 'چلنا', 'chalta': 'چلتا', 'chalti': 'چلتی', 'chalte': 'چلتے',
        'chala': 'چلا', 'chali': 'چلی', 'chale': 'چلے', 'soch': 'سوچ', 'socho': 'سوچو',
        'sochein': 'سوچیں', 'sochna': 'سوچنا', 'socha': 'سوچا', 'rakh': 'رکھ', 'rakho': 'رکھو',
        'rakhein': 'رکھیں', 'rakhna': 'رکھنا', 'rakhta': 'رکھتا', 'rakhti': 'رکھتی', 'rakhte': 'رکھتے',
        'rakha': 'رکھا', 'rakhi': 'رکھی', 'rakhe': 'رکھے', 'le': 'لے', 'lo': 'لو', 'lein': 'لیں',
        'lena': 'لینا', 'leta': 'لیتا', 'leti': 'لیتی', 'lete': 'لیتے', 'liya': 'لیا', 'li': 'لی',
        'de': 'دے', 'do': 'دو', 'dein': 'دیں', 'dena': 'دینا', 'deta': 'دیتا', 'deti': 'دیتی',
        'dete': 'دیتے', 'diya': 'دیا', 'di': 'دی',
        'lagta': 'لگتا', 'lagti': 'لگتی', 'lagte': 'لگتے', 'laga': 'لگا', 'lagi': 'لگی',
        'lage': 'لگے', 'lagna': 'لگنا', 'reh': 'رہ', 'rehta': 'رہتا', 'rehti': 'رہتی', 'rehte': 'رہتے',
        'heh': '', 'haha': 'ہاہا', 'hehe': 'ہاہا',

        # Question Words & Conjunctions
        'kya': 'کیا', 'kaise': 'کیسے', 'kaisa': 'کیسا', 'kaisi': 'کیسی', 'kese': 'کیسے',
        'kyun': 'کیوں', 'kyu': 'کیوں', 'kab': 'کب', 'kahan': 'کہاں', 'kidhar': 'کدھر',
        'kaun': 'کون', 'kon': 'کون', 'kitna': 'کتنا', 'kitni': 'کتنی', 'kitne': 'کتنے',
        'aur': 'اور', 'or': 'اور', 'ya': 'یا', 'lekin': 'لیکن', 'magar': 'مگر', 'par': 'پر',
        'lekn': 'لیکن', 'agar': 'اگر', 'warna': 'ورنہ', 'jab': 'جب', 'tab': 'تب', 'to': 'تو',
        'toh': 'تو', 'isliye': 'اس لیے', 'kyunke': 'کیونکہ', 'kyunki': 'کیونکہ',

        # Adjectives, Adverbs & Emotions
        'bohat': 'بہت', 'bht': 'بہت', 'zyada': 'زیادہ', 'ziyada': 'زیادہ', 'kam': 'کم',
        'acha': 'اچھا', 'achha': 'اچھا', 'achi': 'اچھی', 'achhi': 'اچھی', 'ache': 'اچھے',
        'achhe': 'اچھے', 'bura': 'برا', 'buri': 'بری', 'bure': 'برے', 'khush': 'خوش',
        'khushi': 'خوشی', 'pyara': 'پیارا', 'pyari': 'پیاری', 'pyare': 'پیارے',
        'zaroor': 'ضرور', 'zarur': 'ضرور', 'zaroori': 'ضروری',
        'bilkul': 'بالکل', 'sirf': 'صرف', 'hamesha': 'ہمیشہ', 'kabhi': 'کبھی', 'aaj': 'آج',
        'kal': 'کل', 'ab': 'اب', 'abhi': 'ابھی', 'phir': 'پھر', 'pehle': 'پہلے',
        'baad': 'بعد', 'nazar': 'نظر', 'yaad': 'یاد', 'maza': 'مزہ', 'maze': 'مزے', 'fikar': 'فکر',
        'fikr': 'فکر', 'tension': 'ٹینشن', 'pareshan': 'پریشان', 'thak': 'تھک',
        'aasan': 'آسان', 'mushkil': 'مشکل', 'zabardast': 'زبردست', 'guzra': 'گزرا', 'guzri': 'گزری',
        'guzre': 'گزرے', 'guzar': 'گزر',

        # Nouns, Places & Common Words
        'baat': 'بات', 'bat': 'بات', 'kaam': 'کام', 'dost': 'دوست', 'bhai': 'بھائی',
        'din': 'دن', 'raat': 'رات', 'subah': 'صبح', 'sham': 'شام', 'waqt': 'وقت',
        'aawaz': 'آواز', 'awaz': 'آواز', 'dil': 'دل', 'khayal': 'خیال',
        'madad': 'مدد', 'hazir': 'حاضر', 'haal': 'حال', 'khariat': 'خیریت', 'kheriat': 'خیریت',
        'sath': 'ساتھ', 'liye': 'لیے', 'yahan': 'یہاں', 'idhar': 'ادھر', 'wahan': 'وہاں',
        'udhar': 'ادھر', 'naam': 'نام', 'rest': 'آرام', 'aaram': 'آرام',
        'tabiyat': 'طبیعت', 'tabiat': 'طبیعت', 'kheriat': 'خیریت', 'khairiat': 'خیریت',
        'mehnat': 'محنت', 'zindagi': 'زندگی', 'mashwara': 'مشورہ', 'muskura': 'مسکرا',
        'muskurahat': 'مسکراہٹ', 'befikar': 'بے فکر', 'befikr': 'بے فکر', 'tasalli': 'تسلی',
        'honsla': 'حوصلہ', 'hausla': 'حوصلہ', 'umeed': 'امید', 'shuru': 'شروع',
        'khatam': 'ختم', 'intezar': 'انتظار', 'intizar': 'انتظار', 'zarurat': 'ضرورت',
        'zaroorat': 'ضرورت', 'wajah': 'وجہ', 'waja': 'وجہ', 'qadam': 'قدم',
        'jawab': 'جواب', 'sawal': 'سوال', 'sukoon': 'سکون', 'chain': 'چین',
        'chota': 'چھوٹا', 'choti': 'چھوٹی', 'chote': 'چھوٹے', 'bara': 'بڑا',
        'bari': 'بڑی', 'bare': 'بڑے', 'rasta': 'راستہ', 'raasta': 'راستہ',

        # Particles & Fillers
        'haan': 'ہاں', 'han': 'ہاں', 'ji': 'جی', 'jee': 'جی', 'nahi': 'نہیں', 'ni': 'نہیں',
        'na': 'نہ', 'bhi': 'بھی', 'hi': 'ہی', 'ka': 'کا', 'ki': 'کی', 'ke': 'کے', 'ko': 'کو',
        'se': 'سے', 'pe': 'پہ', 'tak': 'تک', 'arrey': 'ارے', 'sachi': 'سچی'
    }

    PHONETIC_LEXICON = {
        r'\bStonic\b': 'سٹونک',
        r'\bstonic\b': 'سٹونک',
        r'\bstonick\b': 'سٹونک',
        r'\bAI\b': 'اے آئی',
        r'\bai\b': 'اے آئی',
        r'\bPython\b': 'پائتھن',
        r'\bpython\b': 'پائتھن',
        r'\bGitHub\b': 'گٹ ہب',
        r'\bgithub\b': 'گٹ ہب',
        r'\bAPI\b': 'اے پی آئی',
        r'\bapi\b': 'اے پی آئی',
        r'\bFastAPI\b': 'فاسٹ اے پی آئی'
    }

    @classmethod
    def apply_phonetic_lexicon(cls, text: str) -> str:
        """Applies exact Urdu phonetic pronunciations to technical terms and names."""
        if not text:
            return ""
        result = text
        for pattern, replacement in cls.PHONETIC_LEXICON.items():
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        return result

    PHONETIC_PAIRS = [
        ('kh', 'کھ'), ('sh', 'ش'), ('ch', 'چ'), ('th', 'تھ'), ('ph', 'پھ'),
        ('gh', 'غ'), ('jh', 'جھ'), ('dh', 'دھ'), ('bh', 'بھ'), ('aa', 'آ'),
        ('ee', 'ی'), ('oo', 'و'), ('ai', 'ائے'), ('ay', 'ے'), ('ey', 'ے')
    ]
    PHONETIC_CHARS = {
        'a': 'ا', 'b': 'ب', 'p': 'پ', 't': 'ت', 's': 'س', 'j': 'ج',
        'd': 'د', 'r': 'ر', 'z': 'ز', 'k': 'ک', 'g': 'گ', 'l': 'ل',
        'm': 'م', 'n': 'ن', 'w': 'و', 'v': 'و', 'h': 'ہ', 'y': 'ی',
        'f': 'ف', 'q': 'ق', 'x': 'کس', 'c': 'ک', 'i': 'ی', 'u': 'و', 'o': 'و', 'e': 'ے'
    }

    @classmethod
    def _phonetic_transliterate(cls, word: str) -> str:
        w = word.lower()
        res = ''
        i = 0
        while i < len(w):
            matched = False
            for pair, rep in cls.PHONETIC_PAIRS:
                if w.startswith(pair, i):
                    res += rep
                    i += len(pair)
                    matched = True
                    break
            if not matched:
                res += cls.PHONETIC_CHARS.get(w[i], w[i])
                i += 1
        return res

    @classmethod
    def clean_text_for_speech(cls, text: str) -> str:
        """Removes code blocks, URLs, emojis, markdown markup, asterisks, and excess whitespace so TTS sounds completely natural and emotional."""
        if not text:
            return ""
        # Remove markdown code blocks ```...```
        t = re.sub(r'```[\s\S]*?```', '', text)
        # Remove inline code `...`
        t = re.sub(r'`([^`]+)`', r'\1', t)
        # Remove URLs
        t = re.sub(r'https?://\S+', '', t)
        # Remove HTML tags if any
        t = re.sub(r'<[^>]+>', '', t)
        # Remove emojis (Dingbats, Emoticons, Supplemental Symbols, Variation Selectors)
        t = re.sub(r'[\U00010000-\U0010ffff]|[\u2600-\u27bf]|[\ufe00-\ufe0f]', '', t)
        # Remove markdown symbols (*, _, ~, #, >, brackets)
        t = re.sub(r'[*_~#`>\[\]\(\)]', ' ', t)
        # Collapse whitespace
        t = re.sub(r'\s+', ' ', t).strip()
        return t

    @classmethod
    def to_urdu_script(cls, text: str) -> str:
        """Converts Roman Urdu or mixed text to authentic Urdu Nastaliq/Arabic script for 100% natural pronunciation in ur-PK-UzmaNeural."""
        if not text:
            return ""
        # If already containing primarily Urdu/Arabic Unicode characters, return directly
        arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        if arabic_chars > len(text) * 0.3:
            return text

        tokens = re.findall(r'[a-zA-Z]+|[^\w\s]|\s+', text)
        result = []
        for t in tokens:
            if not t.strip() or not t[0].isalpha():
                result.append(t)
                continue
            lower_t = t.lower()
            if lower_t in cls.ROMAN_TO_URDU_MAP:
                result.append(cls.ROMAN_TO_URDU_MAP[lower_t])
            elif lower_t in {'python', 'code', 'api', 'fastapi', 'javascript', 'server', 'system', 'cpu', 'ram', 'linux', 'android', 'phone', 'wifi', 'app', 'link'}:
                result.append(t)
            else:
                converted = cls._phonetic_transliterate(lower_t)
                result.append(converted if converted else t)
        return ''.join(result)

    ENGLISH_MARKERS = {
        'the', 'is', 'are', 'was', 'were', 'you', 'your', 'this', 'that', 'with', 'from',
        'have', 'has', 'had', 'what', 'which', 'who', 'how', 'when', 'where', 'why', 'can',
        'could', 'will', 'would', 'should', 'about', 'there', 'their', 'they', 'our', 'ready',
        'please', 'thanks', 'thank', 'hello', 'good', 'day', 'today', 'quantum', 'computing', 'calculation'
    }

    @classmethod
    def detect_language(cls, text: str) -> str:
        """Detects whether text is Urdu (Arabic script or Roman Urdu) vs Pure English."""
        if any('\u0600' <= char <= '\u06FF' for char in text):
            return "urdu"
        words = [w.strip('.,!?;:\"\'()[]{}').lower() for w in text.split()]
        if not words:
            return "english"
        u_count = sum(1 for w in words if w in cls.ROMAN_URDU_MARKERS)
        e_count = sum(1 for w in words if w in cls.ENGLISH_MARKERS)
        if u_count >= 2 and u_count >= e_count:
            return "urdu"
        if u_count >= 1 and len(words) <= 3 and e_count == 0:
            return "urdu"
        if u_count > e_count and (u_count / max(1, len(words))) >= 0.2:
            return "urdu"
        return "english"

    @classmethod
    async def synthesize(cls, text: str, voice_key: str = "stonic", emotion: str = "calm", speech_text: Optional[str] = None, voice: Optional[str] = None) -> Dict[str, Any]:
        """Synthesizes speech using available neural TTS providers with emotion prosody and dual-channel support."""
        # TTS Throttling
        if not cls._check_throttle():
            return {"success": False, "error": "TTS rate limited - too many requests"}

        if voice:
            voice_key = voice
        text = (text or "").strip()
        speech_text = (speech_text or "").strip() if speech_text else None
        if not text and not speech_text:
            return {"success": False, "error": "Empty text"}

        voice_lower = voice_key.lower()
        preset = cls.VOICE_PRESETS.get(voice_lower, cls.VOICE_PRESETS["stonic"])
        emo_key = (emotion or "calm").lower()
        prosody = cls.EMOTION_PROSODY.get(emo_key, cls.EMOTION_PROSODY["calm"])

        # Intelligent accent routing: Pure Urdu (ur-PK-UzmaNeural) vs Pure English (en-US)
        has_arabic_in_speech = bool(speech_text and any('\u0600' <= char <= '\u06FF' for char in speech_text))
        has_arabic_in_text = bool(any('\u0600' <= char <= '\u06FF' for char in text))
        detected_lang = cls.detect_language(speech_text if speech_text else text)
        is_urdu_spoken = has_arabic_in_speech or has_arabic_in_text or (detected_lang == "urdu")

        if is_urdu_spoken:
            # Switch to pure Pakistani Urdu voice preset
            preset = cls.VOICE_PRESETS["urdu"]

        cls._ensure_env_loaded()
        gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        provider_pref = os.environ.get("STONIC_TTS_PROVIDER", "edge").lower().strip()

        # 0. Primary Choice: Google Gemini Live Native Audio (Real-time, Warm Companion Voice)
        target_text = text if text else (speech_text or "")
        clean_prompt = cls.clean_text_for_speech(target_text)

        if provider_pref == "gemini" and gemini_api_key and not cls._gemini_live_disabled:
            gemini_voice = os.environ.get("GEMINI_TTS_VOICE", "Kore").strip()
            # Keep voice responses conversational (< 55 words) to avoid streaming lag
            words = clean_prompt.split()
            if len(words) > config.voice.TTS_WORD_LIMIT:
                sentences = re.split(r'(?<=[.!?؟\n])\s+', clean_prompt)
                trimmed = []
                curr_len = 0
                for s in sentences:
                    s_words = len(s.split())
                    if curr_len + s_words <= config.voice.TTS_WORD_LIMIT or not trimmed:
                        trimmed.append(s)
                        curr_len += s_words
                    else:
                        break
                clean_prompt = " ".join(trimmed).strip() or " ".join(words[:50])

            gemini_audio_b64 = await cls._call_gemini_live_tts(
                clean_prompt,
                gemini_api_key,
                voice_name=gemini_voice,
                emotion=emo_key,
                is_urdu=is_urdu_spoken
            )
            if gemini_audio_b64:
                return {
                    "success": True,
                    "provider": "gemini-live-audio",
                    "voice": gemini_voice,
                    "voice_name": f"Gemini {gemini_voice} (Natural Companion Voice)",
                    "audio_base64": gemini_audio_b64,
                    "mime_type": "audio/wav",
                    "emotion": emotion
                }
            # Gemini unavailable — fallback to Edge TTS
            print("[TTS Fallback]: Gemini unavailable, trying Edge TTS...")

        # Edge TTS Fallback (always available, no API key needed)
        tmp_path = None
        try:
            import edge_tts
            import tempfile
            edge_voice = preset.get("edge", "en-US-JennyNeural")
            edge_rate = prosody.get("edge_rate", "+0%")
            edge_pitch = prosody.get("edge_pitch", "+0Hz")
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_file:
                tmp_path = tmp_file.name
            
            communicate = edge_tts.Communicate(clean_prompt, edge_voice, rate=edge_rate, pitch=edge_pitch)
            await communicate.save(tmp_path)
            
            with open(tmp_path, "rb") as f:
                audio_bytes = f.read()
            
            if audio_bytes and len(audio_bytes) > 100:
                return {
                    "success": True,
                    "provider": "edge-tts",
                    "voice": edge_voice,
                    "voice_name": f"Edge {edge_voice}",
                    "audio_base64": base64.b64encode(audio_bytes).decode('utf-8'),
                    "mime_type": "audio/mpeg",
                    "emotion": emotion
                }
        except Exception as e:
            print(f"[TTS Error]: Edge TTS failed: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass

        return {"success": False, "error": "All TTS providers failed", "emotion": emotion}

    @classmethod
    async def speak_chunked(
        cls,
        text: str,
        voice_key: str = "stonic",
        emotion: str = "calm",
        cancel_event=None,
    ) -> Dict[str, Any]:
        """Interruption-friendly speech: synthesize sentence by sentence.

        Long replies are split into sentences; between chunks we check
        `cancel_event` (an asyncio.Event). When the human interrupts, the
        caller sets the event and speech stops at the next sentence boundary
        instead of finishing a thought he walked away from.
        Returns per-chunk results plus how many chunks were spoken.
        """
        import re as _re
        import asyncio as _aio

        sentences = [s.strip() for s in _re.split(r"(?<=[.!?।])\\s+", (text or "").strip()) if s.strip()]
        if not sentences:
            return {"success": False, "error": "Empty text", "chunks_spoken": 0}
        chunks = []
        for i, sent in enumerate(sentences):
            if cancel_event is not None:
                try:
                    if cancel_event.is_set():
                        break
                except Exception:
                    pass
            res = await cls.synthesize(sent, voice_key=voice_key, emotion=emotion)
            chunks.append({"index": i, "success": bool(res.get("success")), "result": res})
            if not res.get("success"):
                break
            await _aio.sleep(0)  # yield so a cancel can land between chunks
        spoken = sum(1 for c in chunks if c["success"])
        return {
            "success": spoken > 0,
            "chunks_spoken": spoken,
            "chunks_total": len(sentences),
            "interrupted": spoken < len(sentences),
            "chunks": chunks,
        }

    @classmethod
    async def _call_elevenlabs(cls, text: str, voice_id: str, api_key: str, emotion: str = "calm") -> Optional[str]:
        if getattr(cls, "_elevenlabs_disabled", False):
            return None
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg"
            }
            emo = (emotion or "calm").lower()
            if emo == "happy":
                stability, similarity, style = 0.32, 0.88, 0.70
            elif emo == "empathetic":
                stability, similarity, style = 0.40, 0.82, 0.55
            elif emo == "urgent":
                stability, similarity, style = 0.28, 0.85, 0.80
            elif emo == "playful":
                stability, similarity, style = 0.30, 0.85, 0.65
            elif emo == "curious":
                stability, similarity, style = 0.42, 0.82, 0.45
            else: # sweet natural baseline
                stability, similarity, style = 0.38, 0.85, 0.50

            payload = {
                "text": text[:config.voice.TTS_TEXT_LIMIT],
                "model_id": config.ai_models.ELEVENLABS_MODEL_ID,
                "voice_settings": {
                    "stability": stability,
                    "similarity_boost": similarity,
                    "style": style,
                    "use_speaker_boost": True
                }
            }
            async with httpx.AsyncClient(timeout=config.timeouts.ELEVENLABS_TIMEOUT) as client:
                res = await client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    return base64.b64encode(res.content).decode('utf-8')
                elif res.status_code in (401, 402):
                    cls._failed_voice_ids.add(voice_id)
                    cls._elevenlabs_disabled = True
                    print(f"ElevenLabs notice: API returned {res.status_code}. Disabling ElevenLabs for this session.")
                else:
                    print(f"ElevenLabs TTS returned status {res.status_code} for voice {voice_id}: {res.text[:150]}")
        except Exception as e:
            print(f"ElevenLabs TTS error for voice {voice_id}: {e}")
        return None

    @staticmethod
    async def _call_openai_tts(text: str, voice: str, api_key: str) -> Optional[str]:
        try:
            url = config.api_endpoints.OPENAI_TTS_BASE_URL
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": config.ai_models.OPENAI_TTS_MODEL,
                "input": text[:config.voice.TTS_TEXT_LIMIT],
                "voice": voice
            }
            async with httpx.AsyncClient(timeout=config.timeouts.OPENAI_TTS_TIMEOUT) as client:
                res = await client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    return base64.b64encode(res.content).decode('utf-8')
        except Exception as e:
            print(f"OpenAI TTS error: {e}")
        return None

    @classmethod
    async def _call_gemini_live_tts(cls, text: str, api_key: str, voice_name: str = "Kore", emotion: str = "calm", is_urdu: bool = True) -> Optional[str]:
        """Calls Google Gemini Live Native Audio API via google-genai SDK to generate high-fidelity companion audio."""
        if not text or not text.strip() or not api_key:
            return None
        if getattr(cls, "_gemini_live_disabled", False):
            # Auto re-enable after 5 minutes so Gemini gets another chance
            disabled_at = getattr(cls, "_gemini_disabled_at", 0)
            if time.time() - disabled_at > 300:
                cls._gemini_live_disabled = False
                cls._gemini_consecutive_failures = 0
                print("Gemini Live TTS auto re-enabled after 5min cooldown.")
            else:
                return None
        try:
            from google import genai
            from google.genai import types

            # Text limit from OUR settings config (not the SDK config object)
            from services.config import config as _settings
            settings_text_limit = _settings.voice.GEMINI_LIVE_TEXT_LIMIT

            if not hasattr(cls, "_gemini_client") or cls._gemini_client is None:
                cls._gemini_client = genai.Client(api_key=api_key)
            client = cls._gemini_client
            model = "gemini-2.5-flash-native-audio-latest"

            # Map emotion to tone instruction
            tone_desc = {
                "happy": "bright, cheerful, smiling and sweet",
                "empathetic": "very soft, caring, comforting and tender",
                "playful": "bubbly, friendly and warm",
                "calm": "soft, gentle, affectionate and relaxed",
                "urgent": "focused and brisk"
            }.get(emotion.lower(), "soft, gentle, affectionate companion")

            lang_desc = "Urdu/Hindi" if is_urdu else "English"
            sys_prompt = (
                f"You are a pure text-to-speech engine. Read the user text word for word with an authentic, "
                f"{tone_desc} tone in {lang_desc}. Do not reply, converse, or add any words of your own."
            )

            config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice_name
                        )
                    )
                ),
                system_instruction=types.Content(
                    parts=[types.Part.from_text(text=sys_prompt)]
                )
            )

            chunks = bytearray()

            # Reuse persistent session if available, otherwise create new one
            _session_key = f"{model}:{voice_name}"
            _cached = getattr(cls, "_gemini_live_sessions", {})
            _session = _cached.get(_session_key)

            async def _connect_and_stream():
                nonlocal _session
                # Try reusing cached session
                if _session is not None:
                    try:
                        await _session.send_client_content(
                            turns={"role": "user", "parts": [{"text": text.strip()[:settings_text_limit]}]},
                            turn_complete=True
                        )
                        async for resp in _session.receive():
                            if resp.server_content and resp.server_content.model_turn:
                                for part in resp.server_content.model_turn.parts:
                                    if part.inline_data and part.inline_data.data:
                                        chunks.extend(part.inline_data.data)
                            if resp.server_content and resp.server_content.turn_complete:
                                break
                        return  # success with cached session
                    except Exception:
                        _session = None  # session died, reconnect

                # Create new persistent session — connect() is an @asynccontextmanager,
                # so manually enter it WITHOUT closing (keeps session alive for reuse)
                _cm = client.aio.live.connect(model=model, config=config)
                session = await _cm.__aenter__()
                _session = session
                if not hasattr(cls, "_gemini_live_sessions"):
                    cls._gemini_live_sessions = {}
                cls._gemini_live_sessions[_session_key] = session
                await session.send_client_content(
                    turns={"role": "user", "parts": [{"text": text.strip()[:settings_text_limit]}]},
                    turn_complete=True
                )
                async for resp in session.receive():
                    if resp.server_content and resp.server_content.model_turn:
                        for part in resp.server_content.model_turn.parts:
                            if part.inline_data and part.inline_data.data:
                                chunks.extend(part.inline_data.data)
                    if resp.server_content and resp.server_content.turn_complete:
                        break

            word_count = len(text.split())
            # Live audio streams in real-time pace (~2-3 words/sec spoken).
            # Cold start adds session setup (~3-4s). Budget generously —
            # timeouts here kill the session and force slow reconnects.
            cold_start = _session is None
            stream_timeout = (20.0 if cold_start else max(12.0, word_count * 0.5 + 8.0))
            await asyncio.wait_for(_connect_and_stream(), timeout=stream_timeout)

            if chunks:
                cls._gemini_consecutive_failures = 0
                buf = io.BytesIO()
                with wave.open(buf, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(chunks)
                wav_bytes = buf.getvalue()
                return base64.b64encode(wav_bytes).decode('utf-8')
        except Exception as e:
            err_msg = str(e) or type(e).__name__
            # Temporary timeouts should NOT permanently disable Gemini —
            # only disable on auth/quota errors (invalid API key, 429, permission)
            err_lower = err_msg.lower()
            permanent = any(k in err_lower for k in ("401", "403", "api key", "api_key", "unauthenticated", "quota project"))
            consecutive = getattr(cls, "_gemini_consecutive_failures", 0) + 1
            cls._gemini_consecutive_failures = consecutive
            if permanent or consecutive >= 3:
                cls._gemini_live_disabled = True
                cls._gemini_disabled_at = time.time()
                print(f"Gemini Live TTS disabled due to notice ({err_msg}). Falling back to next available provider.")
            else:
                print(f"Gemini Live TTS retryable notice ({err_msg}). Will retry next call.")
                # Invalidate possibly-dead cached sessions
                cls._gemini_live_sessions = {}
        return None

    # ─────────────────────────────────────────────────────────────────────
    # STREAMING GEMINI TTS — yields raw PCM chunks as they arrive
    # First chunk arrives ~2-3s after send → instant voice start
    # ─────────────────────────────────────────────────────────────────────

    @classmethod
    def _build_gemini_session_config(cls, voice_name: str, emotion: str, is_urdu: bool):
        """Shared LiveConnectConfig builder for Gemini TTS."""
        from google.genai import types
        tone_desc = {
            "happy": "bright, cheerful, smiling and sweet",
            "empathetic": "very soft, caring, comforting and tender",
            "playful": "bubbly, friendly and warm",
            "calm": "soft, gentle, affectionate and relaxed",
            "urgent": "focused and brisk"
        }.get((emotion or "calm").lower(), "soft, gentle, affectionate companion")
        lang_desc = "Urdu/Hindi" if is_urdu else "English"
        sys_prompt = (
            f"You are a pure text-to-speech engine. Read the user text word for word with an authentic, "
            f"{tone_desc} tone in {lang_desc}. Do not reply, converse, or add any words of your own."
        )
        return types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_name
                    )
                )
            ),
            system_instruction=types.Content(
                parts=[types.Part.from_text(text=sys_prompt)]
            )
        )

    @classmethod
    async def stream_gemini_tts(cls, text: str, api_key: str, voice_name: str = "Kore",
                                emotion: str = "calm", is_urdu: bool = True):
        """Async generator: yields base64 PCM chunks the moment Gemini produces them.

        Callers get first audio in ~2-3s (vs 10-15s for full-buffer TTS).
        Yields: {"audio_b64": str, "sample_rate": int, "final": bool}
        """
        if not text or not text.strip() or not api_key:
            return
        if getattr(cls, "_gemini_live_disabled", False):
            disabled_at = getattr(cls, "_gemini_disabled_at", 0)
            if time.time() - disabled_at > 300:
                cls._gemini_live_disabled = False
                cls._gemini_consecutive_failures = 0
                print("Gemini Live TTS auto re-enabled after 5min cooldown.")
            else:
                return
        try:
            from google import genai
            from services.config import config as _settings
            settings_text_limit = _settings.voice.GEMINI_LIVE_TEXT_LIMIT

            if not hasattr(cls, "_gemini_client") or cls._gemini_client is None:
                cls._gemini_client = genai.Client(api_key=api_key)
            client = cls._gemini_client
            model = "gemini-2.5-flash-native-audio-latest"
            config = cls._build_gemini_session_config(voice_name, emotion, is_urdu)

            _session_key = f"{model}:{voice_name}"
            _cached = getattr(cls, "_gemini_live_sessions", {})
            _session = _cached.get(_session_key)

            sent_any = False
            async def _stream():
                nonlocal _session, sent_any
                if _session is not None:
                    try:
                        await _session.send_client_content(
                            turns={"role": "user", "parts": [{"text": text.strip()[:settings_text_limit]}]},
                            turn_complete=True
                        )
                        async for resp in _session.receive():
                            if resp.server_content and resp.server_content.model_turn:
                                for part in resp.server_content.model_turn.parts:
                                    if part.inline_data and part.inline_data.data:
                                        yield part.inline_data.data
                                        sent_any = True
                            if resp.server_content and resp.server_content.turn_complete:
                                return
                        return
                    except Exception:
                        _session = None  # dead session, reconnect below

                _cm = client.aio.live.connect(model=model, config=config)
                _session = await _cm.__aenter__()
                if not hasattr(cls, "_gemini_live_sessions"):
                    cls._gemini_live_sessions = {}
                cls._gemini_live_sessions[_session_key] = _session
                await _session.send_client_content(
                    turns={"role": "user", "parts": [{"text": text.strip()[:settings_text_limit]}]},
                    turn_complete=True
                )
                async for resp in _session.receive():
                    if resp.server_content and resp.server_content.model_turn:
                        for part in resp.server_content.model_turn.parts:
                            if part.inline_data and part.inline_data.data:
                                yield part.inline_data.data
                                sent_any = True
                    if resp.server_content and resp.server_content.turn_complete:
                        return

            word_count = len(text.split())
            cold_start = _session is None
            stream_timeout = (20.0 if cold_start else max(12.0, word_count * 0.5 + 8.0))

            agen = _stream()
            try:
                deadline = asyncio.get_event_loop().time() + stream_timeout
                while True:
                    remaining = deadline - asyncio.get_event_loop().time()
                    if remaining <= 0:
                        raise asyncio.TimeoutError()
                    try:
                        pcm = await asyncio.wait_for(agen.__anext__(), timeout=max(1.0, remaining))
                    except StopAsyncIteration:
                        break
                    if pcm:
                        yield {"audio_b64": base64.b64encode(bytes(pcm)).decode("utf-8"), "sample_rate": 24000, "final": False}
            finally:
                await agen.aclose()

            if sent_any:
                cls._gemini_consecutive_failures = 0
            yield {"audio_b64": "", "sample_rate": 24000, "final": True}
        except Exception as e:
            err_msg = str(e) or type(e).__name__
            err_lower = err_msg.lower()
            permanent = any(k in err_lower for k in ("401", "403", "api key", "api_key", "unauthenticated", "quota project"))
            consecutive = getattr(cls, "_gemini_consecutive_failures", 0) + 1
            cls._gemini_consecutive_failures = consecutive
            if permanent or consecutive >= 3:
                cls._gemini_live_disabled = True
                cls._gemini_disabled_at = time.time()
                print(f"Gemini Live TTS disabled due to notice ({err_msg}).")
            else:
                print(f"Gemini Live TTS retryable notice ({err_msg}). Will retry next call.")
                cls._gemini_live_sessions = {}
            yield {"audio_b64": "", "sample_rate": 24000, "final": True}
